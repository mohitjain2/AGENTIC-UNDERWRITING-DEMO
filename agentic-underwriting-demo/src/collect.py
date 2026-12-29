"""
Collection step.

Walk a borrower's folder, treat each file as a message that arrived on some
channel (WhatsApp, SMS, email, a bank export), and ask the LLM layer to pull
structured candidate fields out of each one. The bank statement is parsed
directly because it is structured and is our highest-trust source of income.
Every candidate remembers which file it came from.
"""
import csv
import os
from typing import List

from .llm import LLMClient
from .schema import Candidate

# How much we trust each channel as a source, before any reconciliation.
CHANNEL_CONFIDENCE = {
    "bank_statement.csv": 0.95,
    "email.txt": 0.75,
    "whatsapp.txt": 0.6,
    "viber.txt": 0.6,
    "sms.txt": 0.5,
}


def collect(borrower_dir: str, llm: LLMClient) -> List[Candidate]:
    candidates: List[Candidate] = []
    for fname in sorted(os.listdir(borrower_dir)):
        path = os.path.join(borrower_dir, fname)
        if fname.endswith(".csv"):
            candidates += _from_bank_csv(path, fname)
            continue
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        conf = CHANNEL_CONFIDENCE.get(fname, 0.5)
        for field, value in llm.extract_fields(text).items():
            candidates.append(Candidate(
                field=field, value=value, source=fname, confidence=conf,
                note=f"extracted from {fname}"))
    return candidates


def _from_bank_csv(path: str, fname: str) -> List[Candidate]:
    """Derive verified monthly income from recurring credits in the statement."""
    credits = []
    with open(path, encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            try:
                amt = float(row["amount"])
            except (KeyError, ValueError):
                continue
            if amt > 0 and "salary" in row.get("description", "").lower():
                credits.append(amt)
    out = []
    if credits:
        verified = round(sum(credits) / len(credits), 2)
        out.append(Candidate(
            field="monthly_income", value=verified, source=fname, confidence=0.95,
            note=f"average of {len(credits)} salary credits in statement"))
    return out
