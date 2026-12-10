"""Command-line chat interface.

    python -m insurebot.cli            # interactive chat
    python -m insurebot.cli --debug    # also print retrieval scores / state per turn
"""
from __future__ import annotations

import argparse
import json

from .config import SETTINGS
from .dialogue import InsuranceAssistant
from .retriever import RetrievalError


def main() -> None:
    ap = argparse.ArgumentParser(description="Insurance Policy Explanation Assistant (P27)")
    ap.add_argument("--debug", action="store_true", help="print trace for each turn")
    args = ap.parse_args()

    try:
        bot = InsuranceAssistant()
    except RetrievalError as e:
        raise SystemExit(f"[setup error] {e}")

    print(f"Insurance Policy Explanation Assistant  (backend: {SETTINGS.llm_backend})")
    print("Type 'help' for examples, 'exit' to quit.\n")
    while True:
        try:
            user = input("You: ")
        except (EOFError, KeyboardInterrupt):
            print("\nBye!")
            break
        reply = bot.respond(user)
        print(f"\nBot: {reply.text}\n")
        if args.debug:
            t = reply.trace
            print(json.dumps({k: t.get(k) for k in
                              ("intent", "retrieval_query", "hits", "inferred_policy",
                               "backend", "generator_notes", "latency_ms", "state_after")},
                             indent=2, ensure_ascii=False), "\n")
        if reply.intent == "exit":
            break


if __name__ == "__main__":
    main()
