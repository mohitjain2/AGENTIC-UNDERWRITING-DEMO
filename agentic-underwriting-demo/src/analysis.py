"""
Financial analysis.

Standard affordability maths, kept deliberately transparent so every number in
the decision can be reproduced by hand: amortised monthly payment, debt-service
ratio (DSR), and a simple risk score. No black box; an auditor can re-derive
each figure from the inputs and the formula.
"""
from dataclasses import dataclass, field
from typing import List

# Annual interest rate assumed for the requested product (demo constant).
ANNUAL_RATE = 0.24

# DSR bands that drive the recommendation.
DSR_APPROVE = 0.40
DSR_DECLINE = 0.55


@dataclass
class Analysis:
    monthly_payment: float
    dsr: float
    income_verified: bool
    risk_score: int            # 0 (worst) .. 100 (best)
    reasons: List[str] = field(default_factory=list)


def monthly_payment(principal: float, term_months: int, annual_rate: float = ANNUAL_RATE) -> float:
    r = annual_rate / 12.0
    if r == 0:
        return principal / term_months
    return principal * r / (1 - (1 + r) ** (-term_months))


def analyse(bf) -> Analysis:
    income = bf.value("monthly_income") or 0.0
    debt = bf.value("existing_monthly_debt") or 0.0
    principal = bf.value("loan_amount_requested") or 0.0
    term = bf.value("loan_term_months") or 1

    pay = round(monthly_payment(principal, term), 2)
    dsr = round((debt + pay) / income, 3) if income else 1.0

    # Income is "verified" when a bank-sourced figure backs the stated one.
    income_rf = bf.resolved.get("monthly_income")
    income_verified = bool(income_rf and "bank_statement" in income_rf.source)

    reasons = []
    score = 100
    if dsr >= DSR_DECLINE:
        score -= 50; reasons.append(f"DSR {dsr:.0%} is above the {DSR_DECLINE:.0%} ceiling")
    elif dsr >= DSR_APPROVE:
        score -= 25; reasons.append(f"DSR {dsr:.0%} is in the review band")
    else:
        reasons.append(f"DSR {dsr:.0%} is within appetite")

    if not income_verified:
        score -= 20; reasons.append("income is stated but not bank-verified")
    else:
        reasons.append("income verified against bank statement")

    if any(rf.conflict for rf in bf.resolved.values()):
        score -= 10; reasons.append("one or more fields had conflicting sources")

    score = max(0, min(100, score))
    return Analysis(monthly_payment=pay, dsr=dsr, income_verified=income_verified,
                    risk_score=score, reasons=reasons)
