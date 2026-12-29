"""
Eval cases.

Two things are checked per borrower:

  1. Correctness: the recommendation matches what the inputs should produce.
  2. Traceability: every number the analysis reports can be traced back to a
     source in the assessment's trace. This is the invariant that matters in a
     regulated setting, so it is an eval, not a nice-to-have.
"""

EXPECTED = {
    "borrower_001": {"recommendation": "APPROVE"},
    "borrower_002": {"recommendation": "REFER_TO_COMMITTEE", "has_conflict": True},
    "borrower_003": {"recommendation": "INCOMPLETE", "missing_contains": "loan_term_months"},
}

# Analysis numbers that must each resolve to a trace entry (when present).
TRACEABLE_FIELDS = [
    "monthly_income",
    "existing_monthly_debt",
    "loan_amount_requested",
    "loan_term_months",
]
