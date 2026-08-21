"""
Rule-based, offline fallback extractor.

This is NOT static canned data -- it runs real regex/keyword heuristics over
whatever RFP text is supplied, so the app is fully demoable without a Gemini
API key. When GEMINI_API_KEY is set, gemini_extractor.py is used instead and
this module is only the safety-net fallback if that call fails.
"""
import re
from typing import Any, Dict, List, Tuple

KNOWN_SKILLS = [
    "Python", "Java", "JavaScript", "TypeScript", "React", "Angular", "Vue",
    "Node.js", "FastAPI", "Django", "Flask", "Spring Boot", ".NET", "C#",
    "C++", "Go", "Rust", "AWS", "Azure", "GCP", "Kubernetes", "Docker",
    "Terraform", "PostgreSQL", "MySQL", "MongoDB", "Redis", "Kafka",
    "Elasticsearch", "Snowflake", "Databricks", "Spark", "Hadoop",
    "Machine Learning", "Deep Learning", "NLP", "LLM", "Generative AI",
    "Data Engineering", "CI/CD", "Jenkins", "GitLab", "Ansible",
    "Cybersecurity", "SOC 2", "FedRAMP", "HIPAA", "Salesforce", "SAP",
    "Power BI", "Tableau", "GraphQL", "Microservices", "Agile", "Scrum",
]

PENALTY_KEYWORDS = [
    "penalty", "penalties", "liquidated damages", "breach", "non-compliance",
    "noncompliance", "forfeit", "termination for cause", "sla credit",
    "service credit", "withhold payment", "damages",
]

MONEY_PATTERN = re.compile(r"\$\s?[\d][\d,]*(?:\.\d+)?\s?(?:million|Million|M|k|K)?")
DURATION_PATTERN = re.compile(
    r"\b\d{1,4}\s?(?:calendar\s)?(?:day|days|week|weeks|month|months|business day|business days)\b",
    re.IGNORECASE,
)
DATE_PATTERN = re.compile(
    r"\b(?:January|February|March|April|May|June|July|August|September|October|November|December)"
    r"\s+\d{1,2},?\s+\d{4}\b"
)


def _sentence_spans(text: str) -> List[Tuple[int, int, str]]:
    """Split text into (start, end, sentence) tuples so matches can be mapped back to their sentence."""
    spans = []
    start = 0
    for m in re.finditer(r"(?<=[.!?])\s+|\n+", text):
        end = m.start()
        sentence = text[start:end].strip()
        if sentence:
            spans.append((start, end, sentence))
        start = m.end()
    tail = text[start:].strip()
    if tail:
        spans.append((start, len(text), tail))
    return spans


def _sentence_for_pos(spans: List[Tuple[int, int, str]], pos: int) -> str:
    for s, e, sentence in spans:
        if s <= pos < e or (pos >= e and (s, e, sentence) == spans[-1]):
            return sentence
    return spans[-1][2] if spans else ""


def mock_extract(text: str) -> Dict[str, Any]:
    spans = _sentence_spans(text)

    money_matches = _dedup_matches(MONEY_PATTERN, text)[:8]

    duration_matches = _dedup_matches(DURATION_PATTERN, text) + _dedup_matches(DATE_PATTERN, text)
    duration_matches = duration_matches[:8]

    penalty_sentences = _sentences_with_keywords(spans, PENALTY_KEYWORDS, limit=6)
    found_skills = [s for s in KNOWN_SKILLS if re.search(rf"\b{re.escape(s)}\b", text, re.IGNORECASE)]

    budget_constraints = []
    if money_matches:
        for amount, pos in money_matches:
            sentence = _sentence_for_pos(spans, pos)
            budget_constraints.append({
                "title": f"Budget figure: {amount}",
                "detail": sentence[:300],
                "value": amount,
                "is_ambiguous": len(money_matches) > 3 or "not to exceed" not in text.lower(),
            })
    else:
        budget_constraints.append({
            "title": "No explicit budget figure found",
            "detail": "The document does not state a clear dollar budget, ceiling, or cost cap. Treat as a compliance gap.",
            "value": "Unspecified",
            "is_ambiguous": True,
        })

    delivery_timelines = []
    if duration_matches:
        for dur, pos in duration_matches:
            sentence = _sentence_for_pos(spans, pos)
            digits = re.match(r"^\d+", dur)
            is_tight = bool(digits) and int(digits.group()) <= 30 and "month" not in dur.lower()
            delivery_timelines.append({
                "title": f"Timeline commitment: {dur}",
                "detail": sentence[:300],
                "value": dur,
                "is_tight": is_tight,
            })
    else:
        delivery_timelines.append({
            "title": "No explicit delivery timeline found",
            "detail": "No milestone dates or duration commitments were detected in the text.",
            "value": "Unspecified",
            "is_tight": False,
        })

    penalty_clauses = []
    if penalty_sentences:
        for sentence in penalty_sentences:
            severity = "high" if any(k in sentence.lower() for k in ["terminat", "forfeit", "liquidated"]) else "medium"
            penalty_clauses.append({
                "title": "Penalty / liability clause detected",
                "detail": sentence[:300],
                "value": severity,
                "severity": severity,
            })
    else:
        penalty_clauses.append({
            "title": "No explicit penalty clause found",
            "detail": "No liquidated damages, SLA credits, or breach/termination penalty language was detected.",
            "value": "none_detected",
            "severity": "low",
        })

    tech_skills = []
    if found_skills:
        for skill in found_skills:
            niche = skill in ["LLM", "Generative AI", "FedRAMP", "SOC 2", "Databricks", "Kubernetes"]
            tech_skills.append({
                "title": skill,
                "detail": f"Required/mentioned technology: {skill}.",
                "value": skill,
                "is_hard_to_source": niche,
            })
    else:
        tech_skills.append({
            "title": "No explicit technology stack found",
            "detail": "The document does not name specific required technologies or certifications.",
            "value": "Unspecified",
            "is_hard_to_source": False,
        })

    word_count = len(text.split())
    summary = (
        f"Heuristic offline analysis of a {word_count}-word RFP document. "
        f"Detected {len(money_matches)} budget reference(s), {len(duration_matches)} timeline reference(s), "
        f"{len(penalty_sentences)} penalty/liability clause(s), and {len(found_skills)} named technology skill(s). "
        "Configure GEMINI_API_KEY for deeper LLM-based extraction and nuanced risk narrative."
    )

    return {
        "title": None,
        "summary": summary,
        "budget_constraints": budget_constraints,
        "delivery_timelines": delivery_timelines,
        "penalty_clauses": penalty_clauses,
        "tech_skills": tech_skills,
    }


def _dedup_matches(pattern: re.Pattern, text: str) -> List[Tuple[str, int]]:
    """Return [(matched_text, start_pos), ...] deduped by matched text, first occurrence wins."""
    seen = set()
    out = []
    for m in pattern.finditer(text):
        value = m.group().strip()
        if value not in seen:
            seen.add(value)
            out.append((value, m.start()))
    return out


def _sentences_with_keywords(spans: List[Tuple[int, int, str]], keywords: List[str], limit: int) -> List[str]:
    hits = []
    for _, _, sentence in spans:
        if len(sentence) < 8:
            continue
        low = sentence.lower()
        if any(k in low for k in keywords):
            hits.append(sentence)
        if len(hits) >= limit:
            break
    return hits
