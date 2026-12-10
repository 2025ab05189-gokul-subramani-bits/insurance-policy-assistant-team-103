"""Command-line chat interface.

    python -m insurebot.cli            # interactive chat
    python -m insurebot.cli --debug    # also print retrieval scores / state per turn
    python -m insurebot.cli --session <id>   # resume a saved conversation (sessions/<id>.json)
"""
from __future__ import annotations

import argparse
import json

from .config import SETTINGS, PROJECT_ROOT
from .dialogue import InsuranceAssistant
from .retriever import RetrievalError

SESSION_DIR = PROJECT_ROOT / "sessions"


def main() -> None:
    ap = argparse.ArgumentParser(description="Insurance Policy Explanation Assistant (P27)")
    ap.add_argument("--debug", action="store_true", help="print trace for each turn")
    ap.add_argument("--session", help="resume a saved session id (file in sessions/)")
    args = ap.parse_args()

    try:
        bot = InsuranceAssistant(session_dir=SESSION_DIR, session_id=args.session)
    except RetrievalError as e:
        raise SystemExit(f"[setup error] {e}")
    except FileNotFoundError as e:
        raise SystemExit(f"[session error] {e}")

    print(f"Insurance Policy Explanation Assistant  (backend: {SETTINGS.llm_backend})")
    print(f"Session {bot.state.session_id} (turn {bot.state.turn}, policy {bot.state.active_policy}) - "
          f"resume later with: python -m insurebot.cli --session {bot.state.session_id}")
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
