# Agentic Underwriting Demo

A small, runnable agent that does the end-to-end underwriting work: it assembles
a borrower's file from messy multi-channel inputs, chases what's missing,
reconciles what doesn't match, runs the financial analysis, and returns a
**decision-ready assessment where every number traces back to its source.**

It runs offline with **no API key and no third-party packages** (Python 3.9+),
so you can clone it and run it in ten seconds.

> **On the data:** every borrower here is synthetic. The messages and bank
> statements were written for this demo; no real borrower or lender data is
> used. This is a demonstration of the *architecture and the reasoning*, not a
> production system.

---

## Why this is built the way it is

Getting an agent to *work* on a clean input is easy. The actual job is the
messy middle, so that is what this repo focuses on:

- **Collection across channels.** Each file in a borrower folder is a message
  that arrived somewhere (WhatsApp, SMS, email, a bank export). The agent asks
  the LLM layer to pull structured fields out of each one, and the structured
  bank statement is parsed directly as the highest-trust income source.
- **Chasing.** If a required field is missing after collection, the agent does
  not guess. It drafts a follow-up message for the channel the borrower used
  and marks the file `INCOMPLETE`. (`borrower_003` shows this.)
- **Reconciliation.** When sources disagree — a stated loan amount of 25,000 on
  WhatsApp vs 20,000 in an email — the agent picks a winner by a clear rule
  (highest-trust source) and **records the conflict and how it resolved it**, so
  a reviewer sees the disagreement, not just the answer. (`borrower_002`.)
- **Traceability.** The assessment carries a full `trace`: for every field, the
  value used, the source, the confidence, any conflict, and every candidate
  behind it. Traceability is an **eval invariant** here, not a comment.
- **Graceful degradation.** If the LLM layer throws on a message (timeout,
  junk, rate-limit), the agent logs it, skips that message, and continues with
  what it has instead of failing the whole run.

## How to run

```bash
python run.py --borrower borrower_001     # one borrower
python run.py --all                       # all three
python evals/run_evals.py                 # the eval suite (exits non-zero on failure)
```

## What you get back

`borrower_001` is affordable and bank-verified, so it approves:

```json
{
  "borrower_id": "borrower_001",
  "recommendation": "APPROVE",
  "analysis": {
    "monthly_income": 4200,
    "existing_monthly_debt": 300,
    "loan_amount_requested": 15000,
    "loan_term_months": 18,
    "monthly_payment": 1000.95,
    "dsr": 0.31,
    "income_verified": true,
    "risk_score": 100
  },
  "reasons": [
    "DSR 31% is within appetite",
    "income verified against bank statement"
  ],
  "trace": {
    "monthly_income": {
      "value": 4200, "source": "bank_statement.csv", "confidence": 0.95,
      "conflict": false,
      "candidates": [
        {"value": 4200, "source": "bank_statement.csv", "confidence": 0.95}
      ]
    }
    // ... one entry per field used in the decision
  }
}
```

The three sample borrowers exercise the three paths:

| Borrower | What it demonstrates | Outcome |
|----------|----------------------|---------|
| `borrower_001` | clean file, bank-verified income | `APPROVE` |
| `borrower_002` | stated vs verified income, **loan-amount conflict reconciled** | `REFER_TO_COMMITTEE` |
| `borrower_003` | **required fields missing → agent chases** | `INCOMPLETE` |

## Layout

```
src/
  agent.py        orchestration, logging, metrics, graceful degradation
  llm.py          pluggable LLM interface + offline StubLLM (swap in a real model here)
  collect.py      multi-channel collection + bank-statement income derivation
  reconcile.py    conflict detection + resolution with recorded provenance
  analysis.py     amortised payment, DSR, transparent risk score
  assessment.py   decision + full trace, serialised to JSON
  schema.py       required fields, candidate/provenance types
data/             synthetic borrower folders
evals/            correctness + traceability eval harness
run.py            CLI
```

## Plugging in a real model

The agent only ever talks to the LLM through `LLMClient` in `src/llm.py`. The
`StubLLM` is a deterministic, offline stand-in so the pipeline is reproducible
and free to run. The exact prompt a real model would receive is kept next to
the stub, and a commented `OpenAILLM` shows that swapping in a live client is
one class, not a rewrite. Nothing in the agent, reconciliation, analysis, or
eval code changes when you switch models — which is the point.

## License

MIT — see [LICENSE](LICENSE).
