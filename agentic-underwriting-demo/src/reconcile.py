"""
Reconciliation step.

Different channels disagree. A borrower says "I make 5,000" on WhatsApp, but
the bank statement shows salary credits averaging 4,200. The agent does not
silently pick one. For each field it gathers every candidate, chooses a winner
by a clear rule (highest-confidence source wins; for income the verified bank
figure wins over a stated figure), and records the conflict and how it was
resolved so a credit committee can see the disagreement, not just the answer.
"""
from collections import defaultdict
from typing import Dict, List

from .schema import Candidate, ResolvedField

# Relative tolerance before two numeric candidates count as a real conflict.
NUMERIC_TOLERANCE = 0.05


def reconcile(candidates: List[Candidate]) -> Dict[str, ResolvedField]:
    by_field: Dict[str, List[Candidate]] = defaultdict(list)
    for c in candidates:
        by_field[c.field].append(c)

    resolved: Dict[str, ResolvedField] = {}
    for field, cands in by_field.items():
        resolved[field] = _resolve_one(field, cands)
    return resolved


def _resolve_one(field: str, cands: List[Candidate]) -> ResolvedField:
    # Winner: highest confidence, ties broken by the larger evidence note.
    winner = max(cands, key=lambda c: (c.confidence, len(c.note)))

    conflict = False
    note = ""
    numeric = [c for c in cands if isinstance(c.value, (int, float))]
    if len(numeric) > 1:
        lo = min(c.value for c in numeric)
        hi = max(c.value for c in numeric)
        if hi > 0 and (hi - lo) / hi > NUMERIC_TOLERANCE:
            conflict = True
            others = ", ".join(f"{c.value:g} [{c.source}]" for c in numeric if c is not winner)
            note = (f"candidates disagreed ({others} vs {winner.value:g} "
                    f"[{winner.source}]); used {winner.source} as highest-trust source")

    return ResolvedField(
        field=field, value=winner.value, source=winner.source,
        confidence=winner.confidence, candidates=cands,
        conflict=conflict, resolution_note=note)
