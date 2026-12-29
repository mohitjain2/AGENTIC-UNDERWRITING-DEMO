#!/usr/bin/env python3
"""
CLI entry point.

    python run.py --borrower borrower_001     # one borrower
    python run.py --all                       # every borrower under data/

Prints the decision-ready assessment as JSON and also writes it to outputs/.
"""
import argparse
import json
import os

from src.agent import Agent

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
OUT_DIR = os.path.join(os.path.dirname(__file__), "outputs")


def run_one(borrower_id: str) -> dict:
    borrower_dir = os.path.join(DATA_DIR, borrower_id)
    assessment = Agent().run(borrower_id, borrower_dir)
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(os.path.join(OUT_DIR, f"{borrower_id}.json"), "w") as fh:
        json.dump(assessment, fh, indent=2)
    return assessment


def main():
    ap = argparse.ArgumentParser(description="Agentic underwriting demo")
    ap.add_argument("--borrower", help="borrower folder name under data/")
    ap.add_argument("--all", action="store_true", help="run every borrower")
    args = ap.parse_args()

    ids = []
    if args.all:
        ids = sorted(d for d in os.listdir(DATA_DIR)
                     if os.path.isdir(os.path.join(DATA_DIR, d)))
    elif args.borrower:
        ids = [args.borrower]
    else:
        ap.error("pass --borrower <id> or --all")

    for bid in ids:
        a = run_one(bid)
        print("\n" + "=" * 70)
        print(json.dumps(a, indent=2))


if __name__ == "__main__":
    main()
