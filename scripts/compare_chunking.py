"""Experiment (Member 1): clause-level chunking vs fixed-size chunking.

For each test question we embed the question and every chunk, take the top-1 chunk,
and count a hit if that chunk contains (overlaps) the expected clause.

    python scripts/compare_chunking.py > evidence/chunking_comparison.txt
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from insurebot.ingest import embed, load_all_chunks  # noqa: E402

FIXED_SIZE = 300      # characters per fixed chunk
OVERLAP = 50          # characters shared between neighbouring fixed chunks

QUESTIONS = [  # (question, policy, expected clause id)
    ("Does the health policy cover maternity expenses?", "HEALTH", "HEALTH-2.6"),
    ("Is there a waiting period for pre-existing diseases?", "HEALTH", "HEALTH-3.3"),
    ("Is hair transplant covered?", "HEALTH", "HEALTH-4.1"),
    ("What is the ambulance limit?", "HEALTH", "HEALTH-2.5"),
    ("What is the room rent limit in ICU?", "HEALTH", "HEALTH-2.2"),
    ("How soon must I inform the insurer if my car is stolen?", "MOTOR", "MOTOR-4.1"),
    ("How much is the compulsory deductible?", "MOTOR", "MOTOR-4.3"),
    ("Will I lose my no claim bonus after a claim?", "MOTOR", "MOTOR-5.2"),
    ("Is engine damage from a flooded road covered?", "MOTOR", "MOTOR-3.5"),
    ("Am I covered for scuba diving injuries?", "TRAVEL", "TRAVEL-3.2"),
    ("What if my checked-in baggage is delayed?", "TRAVEL", "TRAVEL-2.4"),
    ("Within how many days must I submit a claim?", "TRAVEL", "TRAVEL-4.2"),
    ("How much is paid for a flight delay?", "TRAVEL", "TRAVEL-2.6"),
    ("Can I extend my trip?", "TRAVEL", "TRAVEL-5.1"),
]


def clause_chunks(chunks):
    return [{"policy": c.policy_id, "ids": {c.chunk_id}, "text": c.embedding_text()} for c in chunks]


def fixed_chunks(chunks):
    """Concatenate each policy's clause texts, slide a fixed window, remember which clauses each window overlaps."""
    out = []
    for policy in sorted({c.policy_id for c in chunks}):
        text, spans = "", []
        for c in (c for c in chunks if c.policy_id == policy):
            start = len(text)
            text += c.text + " "
            spans.append((start, len(text), c.chunk_id))
        step = FIXED_SIZE - OVERLAP
        for s in range(0, len(text), step):
            e = s + FIXED_SIZE
            ids = {cid for a, b, cid in spans if a < e and b > s}
            out.append({"policy": policy, "ids": ids, "text": text[s:e]})
    return out


def evaluate(name, items):
    vecs = np.array(embed([it["text"] for it in items]))
    hits, rows, spread = 0, [], []
    for q, policy, expected in QUESTIONS:
        qv = np.array(embed([q])[0])
        idx = [i for i, it in enumerate(items) if it["policy"] == policy]
        best = max(idx, key=lambda i: float(vecs[i] @ qv))
        ok = expected in items[best]["ids"]
        hits += ok
        spread.append(len(items[best]['ids']))
        rows.append(f"  {'HIT ' if ok else 'MISS'}  {expected:11}  got {sorted(items[best]['ids'])}  | {q}")
    print(f"\n{name}: {len(items)} chunks, hit@1 = {hits}/{len(QUESTIONS)} ({100 * hits / len(QUESTIONS):.0f} %), "
          f"avg clauses per retrieved chunk = {sum(spread) / len(spread):.2f}")
    print("\n".join(rows))
    return hits


if __name__ == "__main__":
    chunks = load_all_chunks()
    print(f"Chunking comparison on {len(QUESTIONS)} questions (fixed size = {FIXED_SIZE} chars, overlap = {OVERLAP})")
    a = evaluate("Clause-level chunking", clause_chunks(chunks))
    b = evaluate(f"Fixed-size chunking ({FIXED_SIZE} chars)", fixed_chunks(chunks))
    print(f"\nConclusion: clause-level {a}/{len(QUESTIONS)} vs fixed-size {b}/{len(QUESTIONS)}. "
          "A fixed chunk usually spans several clauses, so it cannot be cited as one exact clause; "
          "clause-level chunks give one precise citation per answer.")
