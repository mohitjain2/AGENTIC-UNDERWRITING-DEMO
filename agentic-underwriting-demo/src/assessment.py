"""
Decision-ready assessment.

Turns the analysis into a recommendation and, crucially, attaches the full
trace: every field that fed the decision, which source it came from, its
confidence, and any conflict that was resolved. The whole thing serialises to
JSON so it can be stored, diffed, and handed to a reviewer.
"""
from typing import Dict

from .analysis import Analysis, DSR_APPROVE, DSR_DECLINE


def decide(analysis: Analysis, has_missing: bool) -> str:
    if has_missing:
        return "INCOMPLETE"
    if analysis.dsr < DSR_APPROVE and analysis.income_verified:
        return "APPROVE"
    if analysis.dsr >= DSR_DECLINE:
        return "DECLINE"
    return "REFER_TO_COMMITTEE"


def build_assessment(bf, analysis: Analysis, metrics: Dict) -> Dict:
    recommendation = decide(analysis, bool(bf.missing))

    trace = {}
    for name, rf in bf.resolved.items():
        trace[name] = {
            "value": rf.value,
            "source": rf.source,
            "confidence": rf.confidence,
            "conflict": rf.conflict,
            "resolution_note": rf.resolution_note,
            "candidates": [
                {"value": c.value, "source": c.source, "confidence": c.confidence}
                for c in rf.candidates
            ],
        }

    return {
        "borrower_id": bf.borrower_id,
        "recommendation": recommendation,
        "analysis": {
            "monthly_income": bf.value("monthly_income"),
            "existing_monthly_debt": bf.value("existing_monthly_debt"),
            "loan_amount_requested": bf.value("loan_amount_requested"),
            "loan_term_months": bf.value("loan_term_months"),
            "monthly_payment": analysis.monthly_payment,
            "dsr": analysis.dsr,
            "income_verified": analysis.income_verified,
            "risk_score": analysis.risk_score,
        },
        "reasons": analysis.reasons,
        "missing_fields": bf.missing,
        "follow_ups_sent": bf.follow_ups,
        "trace": trace,
        "run_metrics": metrics,
    }
