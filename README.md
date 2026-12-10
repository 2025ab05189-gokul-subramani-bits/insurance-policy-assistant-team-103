# P27 — Insurance Policy Explanation Assistant

Conversational AI (S1-26_AIMLCZG521) · Assignment 1 · Phase I · Group ID `<GROUP_ID>`

A multi-turn assistant that explains **sample (synthetic) insurance policy wording**: coverage, exclusions,
waiting periods and claim procedures. Every answer is grounded in retrieved policy clauses and cites
them as `[POLICY §clause]`. If the wording doesn't contain the answer, the assistant says so instead of guessing.

**Project allotment:** last-4 digits 5724 + 5148 + 5189 + 5915 = 21976; 21976 mod 50 = 26; P = 26 + 1 = **P27**.

| Lessons | How they are applied |
|---|---|
| L1–L3 | Rule-based intent router, explicit `DialogueState`, clarification and slot-resume, follow-up rewriting, input/output validation, error handling |
| **L6 (selected)** | Semantic retrieval: clause-level chunking, `all-MiniLM-L6-v2` embeddings, Chroma cosine search with per-policy metadata filter, policy inference |
| **L7–L8 (selected)** | Grounded RAG: answers built only from retrieved clauses with citations, similarity threshold, citation validation of LLM output, extractive fallback, "show source" |

## Architecture
See [`docs/architecture.md`](docs/architecture.md) (2 diagrams + component and state tables).

```
user → guardrails → intent router → state (read) → follow-up rewrite → scope decision
     → Chroma retrieval (L6) → grounding check → cited answer (L7–L8) → output validation → state (write) → log
```

## Repository layout
```
data/policies/      3 synthetic policy wordings (HEALTH, MOTOR, TRAVEL)
src/insurebot/      config · ingest · retriever · generator · guardrails · dialogue · cli · web · scenarios
scripts/            run_scenarios.py — executes all use cases, writes evidence/transcripts
tests/              test_units.py, test_functional.py (pytest)
evidence/           transcripts/ (per scenario) · logs/ (JSONL traces) · test_results.txt
docs/               architecture.md
report/             team.json (your details) + report_template.md → scripts/build_report.py → PDF
```

## Prerequisites
* Python **3.10 – 3.13** (3.11 used for development; 3.14 lacks some wheels)
* ~1 GB disk for PyTorch + embedding model; internet once to download `all-MiniLM-L6-v2` from Hugging Face
* Optional: an OpenAI-compatible LLM endpoint (e.g. [Ollama](https://ollama.com) with `qwen2.5:1.5b-instruct`)

## Setup
```bash
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pip install -e .                 # makes `insurebot` importable
cp .env.example .env             # defaults work offline (LLM_BACKEND=extractive)
python -m insurebot.ingest       # build the vector index -> "Indexed 62 clauses ..."
```

## Run
```bash
python -m insurebot.cli              # CLI chat
python -m insurebot.cli --debug      # + retrieval scores, state, latency per turn
streamlit run src/insurebot/web.py   # web UI with live state panel
python scripts/run_scenarios.py      # execute all use cases -> evidence/transcripts/
pytest -v                            # unit + functional + failure-path tests
```
Optional LLM mode: `ollama pull qwen2.5:1.5b-instruct`, then set `LLM_BACKEND=openai_compat` in `.env`.

## Expected input / output
```
You: Is maternity covered under the health plan?
Bot: **SecureCare Individual Health Plan — §2.6 Maternity Benefit**
     Maternity expenses for normal or caesarean delivery are covered up to INR 50,000 per policy year,
     only after a waiting period of 36 months of continuous coverage. [HEALTH §2.6]
     ℹ️ Informational only — ...
You: Is there a waiting period for that?     ← "that" resolved to "Maternity Benefit" from state
You: show source                             ← full clause text of the previous answer
```

## Tests
`pytest -v` runs 5 use cases (UC1–UC5), 6 negative/edge tests (NT1–NT6), context-retention, reset,
LLM-failure fallback and empty-index tests. Results: `evidence/test_results.txt`.

## Limitations
See the report §7. In short: rule-based intent/policy detection is keyword-driven; follow-up rewriting
handles pronoun references only; extractive answers quote rather than paraphrase; three small synthetic
policies; English only; no per-user persistence across sessions.

## Team ownership
See [`CONTRIBUTIONS.md`](CONTRIBUTIONS.md).

## Submission
`SUBMISSION_STEPS.md` has the full checklist. In short: fill in `report/team.json`, then run
`python scripts/build_report.py` and `python scripts/package_submission.py`, and upload `dist/Group_<ID>_A1_PhaseI.zip`.

## Data & safety
All policy documents are **synthetic**, written for this coursework (fictional insurer "Sample Assurance Co.").
No real customer data, credentials or API keys are committed; `.env` is git-ignored.
