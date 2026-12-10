"""Grounded answer generation with citations   (Lessons L2, L7-L8)

Two interchangeable back-ends behind one interface:

* ExtractiveGenerator (default) - no LLM. Picks the sentences of the retrieved
  clauses that are most similar to the question and quotes them with citations.
  Deterministic, free, offline -> fully reproducible for evaluators.
* LLMGenerator - any OpenAI-compatible chat endpoint (Ollama, Groq, OpenAI...).
  Uses a controlled prompt (answer ONLY from context, cite every claim) and the
  output is validated: if it cites a clause that was not retrieved, or the call
  fails, we fall back to the extractive answer (reliability > fluency).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

import numpy as np

from .config import SETTINGS
from .ingest import embed
from .retriever import Hit

SENT_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z(])")
CITATION = re.compile(r"\[(HEALTH|MOTOR|TRAVEL) §(\d+\.\d+)\]")


@dataclass
class Answer:
    text: str
    citations: list[str] = field(default_factory=list)   # e.g. ["HEALTH-2.6"]
    backend: str = "extractive"
    notes: list[str] = field(default_factory=list)       # fallbacks, warnings


# --------------------------------------------------------------------------
class ExtractiveGenerator:
    name = "extractive"

    def generate(self, question: str, hits: list[Hit], history=None) -> Answer:
        primary = hits[0]
        # supporting clauses: same policy, still relevant, different clause
        support = [h for h in hits[1:]
                   if h.policy_id == primary.policy_id
                   and h.score >= max(SETTINGS.min_similarity, primary.score - 0.12)][:1]

        q_vec = np.array(embed([question])[0])
        parts = [f"**{primary.policy_name} — §{primary.clause_id} {primary.clause_title}**",
                 self._best_sentences(q_vec, primary, n=2) + f" {primary.citation}"]
        cites = [primary.chunk_id]
        for h in support:
            parts.append(f"Also relevant — §{h.clause_id} {h.clause_title}: "
                         f"{self._best_sentences(q_vec, h, n=1)} {h.citation}")
            cites.append(h.chunk_id)
        return Answer("\n".join(parts), cites, self.name)

    @staticmethod
    def _best_sentences(q_vec: np.ndarray, hit: Hit, n: int) -> str:
        sents = [s.strip() for s in SENT_SPLIT.split(hit.text) if s.strip()]
        if len(sents) <= n:
            return " ".join(sents)
        scores = np.array(embed(sents)) @ q_vec
        keep = sorted(np.argsort(-scores)[:n])        # keep original order
        return " ".join(sents[i] for i in keep)


# --------------------------------------------------------------------------
SYSTEM_PROMPT = """You are an insurance policy explanation assistant.
Rules (must follow):
1. Answer ONLY using the numbered policy clauses in CONTEXT. Never use outside knowledge.
2. After every factual sentence add its citation exactly as shown in CONTEXT, e.g. [HEALTH §2.6].
3. If CONTEXT does not contain the answer, reply exactly: NOT_IN_CONTEXT
4. Do not give personal, legal, medical or purchase advice; explain the wording only.
5. Be concise: at most {max_words} words, plain language, no headings."""


def build_messages(question: str, hits: list[Hit], history=None) -> list[dict]:
    context = "\n\n".join(
        f"{h.citation} {h.policy_name} — {h.section} — {h.clause_title}\n{h.text}"
        for h in hits)
    msgs = [{"role": "system",
             "content": SYSTEM_PROMPT.format(max_words=SETTINGS.max_answer_words)}]
    for turn in (history or [])[-2:]:                 # short-term memory window
        msgs.append({"role": "user", "content": turn["user"]})
        msgs.append({"role": "assistant", "content": turn["bot"]})
    msgs.append({"role": "user", "content": f"CONTEXT:\n{context}\n\nQUESTION: {question}"})
    return msgs


class LLMGenerator:
    name = "openai_compat"

    def __init__(self):
        self.fallback = ExtractiveGenerator()

    def generate(self, question: str, hits: list[Hit], history=None) -> Answer:
        import requests
        try:
            r = requests.post(
                f"{SETTINGS.llm_base_url.rstrip('/')}/chat/completions",
                headers={"Authorization": f"Bearer {SETTINGS.llm_api_key}"},
                json={"model": SETTINGS.llm_model, "temperature": 0,
                      "messages": build_messages(question, hits, history)},
                timeout=SETTINGS.llm_timeout_s,
            )
            r.raise_for_status()
            text = r.json()["choices"][0]["message"]["content"].strip()
        except Exception as exc:                      # network / auth / model errors
            ans = self.fallback.generate(question, hits, history)
            ans.notes.append(f"LLM call failed ({type(exc).__name__}); used extractive fallback")
            return ans

        ok, cites, reason = validate_citations(text, hits)
        if not ok:
            ans = self.fallback.generate(question, hits, history)
            ans.notes.append(f"LLM output rejected ({reason}); used extractive fallback")
            return ans
        return Answer(text, cites, self.name)


def validate_citations(text: str, hits: list[Hit]) -> tuple[bool, list[str], str]:
    """Output validation for grounding: every citation must point to a retrieved clause."""
    if "NOT_IN_CONTEXT" in text:
        return False, [], "model reported not in context"
    found = [f"{p}-{c}" for p, c in CITATION.findall(text)]
    if not found:
        return False, [], "no citations"
    allowed = {h.chunk_id for h in hits}
    bad = [c for c in found if c not in allowed]
    if bad:
        return False, [], f"cited non-retrieved clauses {bad}"
    return True, list(dict.fromkeys(found)), ""


def get_generator():
    return LLMGenerator() if SETTINGS.llm_backend == "openai_compat" else ExtractiveGenerator()
