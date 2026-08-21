"""
Deterministic, explainable risk scoring + mitigation recommendation engine.

Runs on top of whatever extract_rfp_fields() returned (Gemini or the offline
heuristic fallback) so the score/flags/recommendations are always available
and reproducible, regardless of which extraction path produced the fields.
"""
from typing import Any, Dict, List, Tuple

# Per-category cap on how much that category can contribute to the overall
# 0-100 score. Penalties matter most for bid risk, budget ambiguity next,
# then timeline pressure, then resourcing/skill-availability risk.
CATEGORY_CAPS = {"budget": 35, "timeline": 30, "penalty": 45, "skill": 20}


def _budget_item(item: Dict[str, Any]) -> Tuple[int, bool]:
    if item.get("is_ambiguous"):
        return 18, True
    return 4, False


def _timeline_item(item: Dict[str, Any]) -> Tuple[int, bool]:
    if item.get("is_tight"):
        return 15, True
    return 3, False


def _penalty_item(item: Dict[str, Any]) -> Tuple[int, bool]:
    severity = (item.get("severity") or "low").lower()
    if severity == "high":
        return 25, True
    if severity == "medium":
        return 12, True
    return 3, False


def _skill_item(item: Dict[str, Any]) -> Tuple[int, bool]:
    if item.get("is_hard_to_source"):
        return 10, True
    return 2, False


ITEM_SCORERS = {
    "budget": (_budget_item, "budget_constraints"),
    "timeline": (_timeline_item, "delivery_timelines"),
    "penalty": (_penalty_item, "penalty_clauses"),
    "skill": (_skill_item, "tech_skills"),
}


def _risk_reason(category: str, item: Dict[str, Any], weight: int) -> str:
    if category == "budget":
        return "Budget figure is ambiguous, unstated, or contradictory -- exposes the bid to cost overrun disputes."
    if category == "timeline":
        return "Delivery window is unusually aggressive relative to the described scope -- elevates schedule-slip risk."
    if category == "penalty":
        severity = (item.get("severity") or "low").lower()
        if severity == "high":
            return "High-severity penalty/termination clause -- material financial exposure on non-performance."
        return "Penalty or SLA-credit clause present -- monitor performance closely against this obligation."
    if category == "skill":
        return "Niche or hard-to-source skill requirement -- staffing risk could delay delivery or require subcontracting."
    return ""


def score_extraction(parsed: Dict[str, Any]) -> Dict[str, Any]:
    """
    Takes the raw dict from extract_rfp_fields() and returns:
      {
        "requirements": [ {category, title, detail, value, is_high_risk, risk_reason, risk_weight}, ... ],
        "overall_risk_score": float,
        "risk_level": "low"|"medium"|"high"|"critical",
        "recommendations": [ {requirement_index, priority, recommendation}, ... ],
        "summary": str,
        "title": str | None,
      }
    """
    requirements: List[Dict[str, Any]] = []
    category_totals = {"budget": 0, "timeline": 0, "penalty": 0, "skill": 0}

    for category, (scorer, field_name) in ITEM_SCORERS.items():
        for item in parsed.get(field_name, []) or []:
            weight, is_high_risk = scorer(item)
            category_totals[category] += weight
            requirements.append({
                "category": category,
                "title": item.get("title") or category.title(),
                "detail": item.get("detail"),
                "value": item.get("value") or item.get("severity"),
                "is_high_risk": is_high_risk,
                "risk_reason": _risk_reason(category, item, weight) if is_high_risk else None,
                "risk_weight": weight,
            })

    contribution = sum(min(category_totals[c], CATEGORY_CAPS[c]) for c in CATEGORY_CAPS)
    overall_risk_score = round(min(100, contribution), 1)

    if overall_risk_score >= 75:
        risk_level = "critical"
    elif overall_risk_score >= 50:
        risk_level = "high"
    elif overall_risk_score >= 25:
        risk_level = "medium"
    else:
        risk_level = "low"

    recommendations = _build_recommendations(requirements, risk_level)

    return {
        "requirements": requirements,
        "overall_risk_score": overall_risk_score,
        "risk_level": risk_level,
        "recommendations": recommendations,
        "summary": parsed.get("summary"),
        "title": parsed.get("title"),
    }


REC_TEMPLATES = {
    "budget": "Request written budget clarification or a not-to-exceed ceiling from the issuing agency before bid submission for: '{title}'. Build a contingency line (10-15%) into the pricing model to absorb ambiguity.",
    "timeline": "Negotiate a phased delivery schedule or milestone-based extension for '{title}'. Pre-allocate senior staff and flag this milestone in the project plan as at-risk from kickoff.",
    "penalty": "Route '{title}' to legal/contracts review before signature. Consider negotiating a cure period or capping liquidated damages, and price the residual risk into the proposal.",
    "skill": "Begin sourcing for '{title}' immediately (internal bench, subcontractor, or contractor network) rather than waiting for award -- lead time on niche skills is the most common cause of staffing-related delivery slips.",
}


def _build_recommendations(requirements: List[Dict[str, Any]], risk_level: str) -> List[Dict[str, Any]]:
    recs: List[Dict[str, Any]] = []
    for idx, req in enumerate(requirements):
        if not req["is_high_risk"]:
            continue
        template = REC_TEMPLATES.get(req["category"])
        if not template:
            continue
        priority = "high" if req["risk_weight"] >= 18 else ("medium" if req["risk_weight"] >= 10 else "low")
        recs.append({
            "requirement_index": idx,
            "priority": priority,
            "recommendation": template.format(title=req["title"]),
        })

    if risk_level in ("high", "critical"):
        recs.append({
            "requirement_index": None,
            "priority": "high",
            "recommendation": (
                "Overall bid risk is elevated -- convene a go/no-go review with capture management, legal, and "
                "delivery leads before final submission, and consider a risk premium in the price-to-win model."
            ),
        })
    elif not recs:
        recs.append({
            "requirement_index": None,
            "priority": "low",
            "recommendation": "No material compliance risks detected. Proceed with standard proposal review checklist.",
        })

    return recs
