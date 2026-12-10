"""Semantic retrieval over the clause index   (Lesson L6)

Returns the top-k clauses by cosine similarity, optionally restricted to one
policy with a metadata filter. Also offers `infer_policy()`, used by the
dialogue manager to decide whether an un-scoped question clearly belongs to one
policy or whether it must ask a clarifying question.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .config import SETTINGS
from .ingest import embed, get_collection

# Policy names are removed from the query before embedding: scope is already
# handled by the metadata filter, and words like "travel policy cover" otherwise
# inflate similarity for questions the documents cannot answer
# (see scripts/calibrate_retrieval.py, NT3: 0.384 -> 0.171).
POLICY_MENTION = re.compile(r"\b(the |my )?(health|motor|travel|securecare|drivesafe|globeguard)"
                            r"( insurance)?( policy| plan)?\b", re.I)
STOPWORDS = set("a an the is are am i my me do does did for of on in to with what if how much many "
                "soon must be by from and or it that this there any under per".split())
KEYWORD_WEIGHT = 0.10   # hybrid score = cosine + 0.10 * share of query terms found in clause


def clean_query(q: str) -> str:
    cleaned = re.sub(r"\s+", " ", POLICY_MENTION.sub(" ", q)).strip(" ,")
    return cleaned or q


def terms(s: str) -> set[str]:
    """Very light normalisation: lowercase, drop stopwords, strip common suffixes."""
    return {re.sub(r"(ing|ed|es|s)$", "", w) for w in re.findall(r"[a-z]+", s.lower())
            if w not in STOPWORDS and len(w) > 2}


@dataclass
class Hit:
    chunk_id: str
    policy_id: str
    policy_name: str
    section: str
    clause_id: str
    clause_title: str
    text: str
    similarity: float   # cosine similarity in [-1, 1]
    score: float = 0.0  # hybrid score used for ranking and thresholds

    @property
    def citation(self) -> str:
        return f"[{self.policy_id} §{self.clause_id}]"


class RetrievalError(RuntimeError):
    """Raised when the vector store is missing or unreadable."""


class Retriever:
    def __init__(self, top_k: int | None = None):
        self.top_k = top_k or SETTINGS.top_k
        self._col = get_collection()
        if self._col.count() == 0:
            raise RetrievalError(
                "Vector index is empty. Run `python -m insurebot.ingest` first."
            )

    def search(self, query: str, policy_id: str | None = None,
               k: int | None = None) -> list[Hit]:
        """Dense retrieval (Chroma, cosine) followed by a light keyword re-rank."""
        where = {"policy_id": policy_id} if policy_id else None
        q = clean_query(query)
        q_terms = terms(q)
        res = self._col.query(
            query_embeddings=embed([q]),
            n_results=k or self.top_k,
            where=where,
        )
        hits = []
        for cid, doc, meta, dist in zip(res["ids"][0], res["documents"][0],
                                        res["metadatas"][0], res["distances"][0]):
            cos = 1.0 - dist
            overlap = len(q_terms & terms(meta["clause_title"] + " " + doc)) / max(1, len(q_terms))
            hits.append(Hit(
                chunk_id=cid, text=doc, similarity=round(cos, 4),
                score=round(cos + KEYWORD_WEIGHT * overlap, 4),
                policy_id=meta["policy_id"], policy_name=meta["policy_name"],
                section=meta["section"], clause_id=meta["clause_id"],
                clause_title=meta["clause_title"],
            ))
        return sorted(hits, key=lambda h: h.score, reverse=True)

    def get_clause(self, chunk_id: str) -> Hit | None:
        res = self._col.get(ids=[chunk_id])
        if not res["ids"]:
            return None
        meta = res["metadatas"][0]
        return Hit(chunk_id=chunk_id, text=res["documents"][0], similarity=1.0,
                   policy_id=meta["policy_id"], policy_name=meta["policy_name"],
                   section=meta["section"], clause_id=meta["clause_id"],
                   clause_title=meta["clause_title"])

    def infer_policy(self, query: str) -> tuple[str | None, list[Hit]]:
        """Search across all policies; return the winning policy or None if ambiguous.

        Decision rule: take the best hit per policy. If the best policy beats the
        runner-up by at least `ambiguity_margin` -> that policy wins.
        Otherwise the question is ambiguous (e.g. "what is the deductible?" exists
        in both motor and travel) and the bot should ask the user.
        """
        hits = self.search(query, k=SETTINGS.top_k * 3)
        best: dict[str, float] = {}
        for h in hits:
            best[h.policy_id] = max(best.get(h.policy_id, -1.0), h.score)
        ranked = sorted(best.items(), key=lambda kv: kv[1], reverse=True)
        if not ranked or ranked[0][1] < SETTINGS.min_similarity:
            return None, hits
        if len(ranked) == 1 or ranked[0][1] - ranked[1][1] >= SETTINGS.ambiguity_margin:
            return ranked[0][0], hits
        return None, hits
