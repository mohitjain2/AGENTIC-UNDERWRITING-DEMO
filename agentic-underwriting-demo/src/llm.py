"""
Pluggable LLM layer.

The agent talks to an LLM only through this interface. In production the
extraction step is an LLM call: "here is an unstructured message, return the
borrower fields you can find as JSON." For a demo that has to run offline and
be deterministic for evals, we ship a StubLLM that does the same job with
regex. Swapping in a real model is one class, not a rewrite, which is the
point: the agent's logic does not care which one it is talking to.

StubLLM is honest about what it is. It is NOT a language model; it is a
deterministic stand-in so the pipeline is reproducible and free to run. Every
place a real model would be called is marked, and the prompt we *would* send
is kept next to the stub so the intent is auditable.
"""
import json
import re
from typing import Dict


EXTRACTION_PROMPT = """You are extracting loan-application fields from a raw message.
Return ONLY JSON with any of these keys you find:
  full_name, monthly_income, stated_income, existing_monthly_debt,
  loan_amount_requested, loan_term_months, employer, employment_months
Amounts are numbers (no currency symbols). If a field is absent, omit it.
Message:
\"\"\"{message}\"\"\"
"""


class LLMClient:
    """Interface the agent depends on."""
    name = "base"

    def extract_fields(self, message: str) -> Dict:
        raise NotImplementedError


class StubLLM(LLMClient):
    """
    Offline, deterministic extractor. Stands in for an LLM call so the demo
    runs with no API key and gives the same answer every time (which is what
    you want underneath an eval harness).
    """
    name = "stub"

    _money = r"(?:USD|\$|MXN|PHP|₱)?\s*([\d,]+(?:\.\d+)?)"

    def extract_fields(self, message: str) -> Dict:
        m = message
        out: Dict = {}

        name = re.search(r"(?:my name is|name[:\-]|this is)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,2})", m, re.I)
        if name:
            out["full_name"] = name.group(1).strip()

        inc = re.search(r"(?:i (?:make|earn)|income (?:is|of)|salary (?:is|of)|take home)\D{0,12}" + self._money, m, re.I)
        if inc:
            out["stated_income"] = _num(inc.group(1))

        debt = re.search(r"(?:existing|current|monthly)?\s*(?:debt|emi|repayments?|installments?)\D{0,12}" + self._money, m, re.I)
        if debt:
            out["existing_monthly_debt"] = _num(debt.group(1))

        loan = re.search(r"(?:need|want|requesting|apply(?:ing)? for|loan of)\D{0,12}" + self._money, m, re.I)
        if loan:
            out["loan_amount_requested"] = _num(loan.group(1))

        term = re.search(r"(\d{1,2})\s*(?:months?|month term|mo\b)", m, re.I)
        if term:
            out["loan_term_months"] = int(term.group(1))
        else:
            yrs = re.search(r"(\d)\s*years?", m, re.I)
            if yrs:
                out["loan_term_months"] = int(yrs.group(1)) * 12

        emp = re.search(r"(?:work at|employed (?:at|by)|employer[:\-])\s+([A-Z][\w& ]{2,30})", m)
        if emp:
            out["employer"] = emp.group(1).strip()

        emo = re.search(r"(\d{1,3})\s*(?:months|years)\s*(?:at|with|of employment)", m, re.I)
        if emo:
            n = int(emo.group(1))
            out["employment_months"] = n * 12 if "year" in emo.group(0).lower() else n

        return out


def _num(s: str) -> float:
    return float(s.replace(",", ""))


# --- How you would plug in a real model (kept here on purpose) ---------------
# class OpenAILLM(LLMClient):
#     name = "openai"
#     def __init__(self, client, model="gpt-4o-mini"):
#         self.client, self.model = client, model
#     def extract_fields(self, message: str) -> Dict:
#         resp = self.client.chat.completions.create(
#             model=self.model, response_format={"type": "json_object"},
#             messages=[{"role": "user",
#                        "content": EXTRACTION_PROMPT.format(message=message)}])
#         return json.loads(resp.choices[0].message.content)
