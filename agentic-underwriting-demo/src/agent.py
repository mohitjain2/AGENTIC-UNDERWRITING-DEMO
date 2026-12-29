"""
The agent.

Orchestrates the full assessment as a sequence of steps and keeps a running
log and metrics. Two things here are the actual job, not the happy path:

  * Chasing. If a required field is missing after collection, the agent does
    not guess. It drafts a follow-up message for the channel the borrower used
    and marks the file INCOMPLETE. In production that message goes out; here we
    record it so the behaviour is visible and testable.

  * Graceful degradation. If the LLM layer throws on a message (a real model
    times out, returns junk, or rate-limits), the agent logs it, skips that one
    message, and carries on with what it has rather than failing the whole run.
"""
import time
from typing import Dict, List

from .assessment import build_assessment
from .analysis import analyse
from .collect import CHANNEL_CONFIDENCE
from .llm import LLMClient, StubLLM
from .reconcile import reconcile
from .schema import BorrowerFile, Candidate, REQUIRED_FIELDS

import csv
import os


class Agent:
    def __init__(self, llm: LLMClient = None):
        self.llm = llm or StubLLM()
        self.log: List[str] = []
        self.metrics = {"llm_calls": 0, "llm_failures": 0, "messages_seen": 0}

    def _step(self, msg: str):
        self.log.append(msg)

    def _collect(self, borrower_dir: str) -> List[Candidate]:
        candidates: List[Candidate] = []
        for fname in sorted(os.listdir(borrower_dir)):
            path = os.path.join(borrower_dir, fname)
            self.metrics["messages_seen"] += 1
            if fname.endswith(".csv"):
                candidates += self._bank(path, fname)
                continue
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
            try:
                self.metrics["llm_calls"] += 1
                fields = self.llm.extract_fields(text)
            except Exception as exc:                      # graceful degradation
                self.metrics["llm_failures"] += 1
                self._step(f"[warn] extraction failed on {fname} ({exc}); skipping")
                continue
            conf = CHANNEL_CONFIDENCE.get(fname, 0.5)
            for field, value in fields.items():
                candidates.append(Candidate(field, value, fname, conf,
                                            f"extracted from {fname}"))
            self._step(f"collected {len(fields)} field(s) from {fname}")
        return candidates

    def _bank(self, path: str, fname: str) -> List[Candidate]:
        credits = []
        with open(path, encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                try:
                    amt = float(row["amount"])
                except (KeyError, ValueError):
                    continue
                if amt > 0 and "salary" in row.get("description", "").lower():
                    credits.append(amt)
        if not credits:
            return []
        verified = round(sum(credits) / len(credits), 2)
        self._step(f"derived verified income {verified:g} from {len(credits)} "
                   f"salary credits in {fname}")
        return [Candidate("monthly_income", verified, fname, 0.95,
                          f"average of {len(credits)} salary credits")]

    def _chase(self, bf: BorrowerFile):
        for name in REQUIRED_FIELDS:
            if name not in bf.resolved:
                bf.missing.append(name)
                bf.follow_ups.append(_draft_follow_up(name))
                self._step(f"required field '{name}' missing -> drafted follow-up")

    def run(self, borrower_id: str, borrower_dir: str) -> Dict:
        t0 = time.time()
        self._step(f"=== assessing {borrower_id} ===")

        candidates = self._collect(borrower_dir)
        resolved = reconcile(candidates)
        for name, rf in resolved.items():
            if rf.conflict:
                self._step(f"reconciled '{name}': {rf.resolution_note}")

        bf = BorrowerFile(borrower_id=borrower_id, resolved=resolved)
        self._chase(bf)

        analysis = analyse(bf)
        self.metrics["latency_ms"] = round((time.time() - t0) * 1000, 1)
        self.metrics["model"] = self.llm.name

        assessment = build_assessment(bf, analysis, self.metrics)
        assessment["agent_log"] = self.log
        self._step(f"recommendation: {assessment['recommendation']} "
                   f"(risk {analysis.risk_score}, DSR {analysis.dsr:.0%})")
        return assessment


def _draft_follow_up(field_name: str) -> str:
    asks = {
        "monthly_income": "Could you share your latest payslip or bank statement so we can confirm your monthly income?",
        "existing_monthly_debt": "Do you have any existing loan or card repayments each month? If so, how much?",
        "loan_amount_requested": "How much would you like to borrow?",
        "loan_term_months": "Over how many months would you like to repay?",
        "full_name": "Could you confirm your full name as it appears on your ID?",
    }
    return asks.get(field_name, f"Could you provide your {field_name.replace('_', ' ')}?")
