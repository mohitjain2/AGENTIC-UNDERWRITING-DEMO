#!/usr/bin/env python3
"""
Run the eval suite.

    python evals/run_evals.py

Exits non-zero if any case fails, so it drops straight into CI.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.agent import Agent                      # noqa: E402
from evals.eval_cases import EXPECTED, TRACEABLE_FIELDS  # noqa: E402

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")


def check(bid: str, expect: dict):
    a = Agent().run(bid, os.path.join(DATA_DIR, bid))
    fails = []

    if a["recommendation"] != expect["recommendation"]:
        fails.append(f"recommendation {a['recommendation']} != {expect['recommendation']}")

    if expect.get("has_conflict") and not any(
            t["conflict"] for t in a["trace"].values()):
        fails.append("expected a reconciled conflict, found none")

    mc = expect.get("missing_contains")
    if mc and mc not in a["missing_fields"]:
        fails.append(f"expected '{mc}' in missing_fields")

    # traceability invariant
    for f in TRACEABLE_FIELDS:
        if a["analysis"].get(f) is not None and f not in a["trace"]:
            fails.append(f"analysis uses '{f}' but it is not in the trace")

    return fails


def main():
    total = 0
    failed = 0
    for bid, expect in EXPECTED.items():
        total += 1
        fails = check(bid, expect)
        if fails:
            failed += 1
            print(f"FAIL {bid}")
            for f in fails:
                print(f"     - {f}")
        else:
            print(f"PASS {bid}")
    print(f"\n{total - failed}/{total} passed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
