"""
Borrower file schema.

A real underwriting file is assembled from scraps: a WhatsApp voice-note
transcript, a photo of a payslip, a bank statement CSV, an SMS reply. Each
scrap gives us one or more *candidate* values for a field. We never store a
bare value; we store where it came from and how sure we are. That provenance
is what lets a final number survive an auditor.
"""
from dataclasses import dataclass, field
from typing import Any, List, Optional


# Fields the financial analysis cannot run without. The agent will chase any
# of these that are missing before it will produce a decision.
REQUIRED_FIELDS = [
    "full_name",
    "monthly_income",
    "existing_monthly_debt",
    "loan_amount_requested",
    "loan_term_months",
]

# Fields that improve confidence but are not blocking.
OPTIONAL_FIELDS = ["employer", "employment_months", "stated_income"]


@dataclass
class Candidate:
    """One value for one field, extracted from one source."""
    field: str
    value: Any
    source: str          # e.g. "whatsapp.txt" or "bank_statement.csv"
    confidence: float     # 0..1, how much we trust this extraction
    note: str = ""        # how it was derived (for the audit trail)


@dataclass
class ResolvedField:
    """The value the agent decided to use, plus every candidate behind it."""
    field: str
    value: Any
    source: str
    confidence: float
    candidates: List[Candidate] = field(default_factory=list)
    conflict: bool = False
    resolution_note: str = ""


@dataclass
class BorrowerFile:
    borrower_id: str
    resolved: dict = field(default_factory=dict)   # field -> ResolvedField
    missing: List[str] = field(default_factory=list)
    follow_ups: List[str] = field(default_factory=list)  # messages to send

    def value(self, name: str) -> Optional[Any]:
        rf = self.resolved.get(name)
        return rf.value if rf else None
