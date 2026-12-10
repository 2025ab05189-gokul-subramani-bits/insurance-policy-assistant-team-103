"""Retrieval calibration experiment (L6): compare raw query vs cleaned query +
hybrid (cosine + keyword overlap) re-rank, and look at similarity margins
between relevant and irrelevant questions to choose MIN_SIMILARITY.

    python scripts/calibrate_retrieval.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from insurebot.ingest import embed           # noqa: E402
from insurebot.retriever import Retriever    # noqa: E402


QUESTIONS = [  # (tag, question, policy, expected clause or None if not answerable)
    ("UC1", "Does the health policy cover maternity expenses?", "HEALTH", "HEALTH-2.6"),
    ("UC5a", "Am I covered for injuries from scuba diving on my trip abroad?", "TRAVEL", "TRAVEL-3.2"),
    ("UC5b", "What if my checked-in baggage is delayed?", "TRAVEL", "TRAVEL-2.4"),
    ("UC4b", "For the travel policy, within how many days must I submit a claim?", "TRAVEL", "TRAVEL-4.2"),
    ("NT6", "what is the ambulance limit in the health policy?", "HEALTH", "HEALTH-2.5"),
    ("X1", "Does the health policy cover hair transplant?", "HEALTH", "HEALTH-4.1"),
    ("X2", "Is a tyre puncture covered in the motor policy?", "MOTOR", "MOTOR-2.6"),
    ("X3", "Does the travel policy cover lost luggage?", "TRAVEL", "TRAVEL-2.4"),
    ("X5", "Is there a waiting period for Maternity Benefit?", "HEALTH", "HEALTH-2.6"),
    ("NT3", "Does the travel policy cover my pet dog's vet bills?", "TRAVEL", None),
    ("X4", "Does the motor policy cover my house?", "MOTOR", None),
    ("X6", "Does the health policy cover my laptop repair?", "HEALTH", None),
]

if __name__ == "__main__":
    r = Retriever()
    print(f"{'tag':5} {'expected':11} | {'raw top1':22} | {'clean+hybrid top1':30}")
    for tag, q, p, exp in QUESTIONS:
        # baseline: raw query, pure dense cosine (bypasses Retriever.search's cleaning/re-rank)
        res = r._col.query(query_embeddings=embed([q]), n_results=1, where={"policy_id": p})
        raw_id, raw_cos = res["ids"][0][0], 1 - res["distances"][0][0]
        best = r.search(q, policy_id=p, k=4)[0]          # production path: clean + hybrid
        print(f"{tag:5} {str(exp):11} | {raw_id:11} {raw_cos:.3f}     | "
              f"{best.chunk_id:11} cos={best.similarity:.3f} hyb={best.score:.3f}")
