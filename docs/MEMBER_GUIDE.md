# Member guide — Group 103 · P27 Insurance Policy Explanation Assistant

Each member owns one module. To get the individual marks (2 of the 10) you must:
1. **Understand** your files (read them, run them, and answer the viva questions below).
2. **Make your own change** (the task below), commit it from **your own GitHub account**, and open a pull request (PR).
3. **Review** one teammate's PR (add at least one real comment, then approve).
4. **Present about 4 minutes** in the video: show your code, run it, and explain one challenge **you** solved.
5. **Send Gokul**: your commit ID(s), your video start–end time, your challenge (2–3 lines, your own words) and your AI-use note.

Repository: https://github.com/2025ab05189-gokul-subramani-bits/insurance-policy-assistant-team-103

Setup (once): `git clone https://github.com/2025ab05189-gokul-subramani-bits/insurance-policy-assistant-team-103.git`,
then follow `README.md` → *Setup*. The app runs and `pytest -q` shows `20 passed` only once all four modules are pushed.

```bash
git checkout -b <yourname>-<module>          # e.g. raju-ingest
# ...make your change...
pytest -q                                    # must still pass (add your new test)
git add -A && git commit -m "<module>: <what you changed>"
git push -u origin <yourname>-<module>       # then open a PR on GitHub
```

---

## Member 1 — Raju Challoju (2025AA05724) · Data, ingestion & indexing (L6)

| | |
|---|---|
| **Owns** | `data/policies/*.md`, `src/insurebot/ingest.py` → `parse_front_matter`, `chunk_policy`, `load_all_chunks`, `embed`, `build_index` |
| **Tests** | `test_chunking_one_chunk_per_clause`, `test_empty_index_raises_clear_error` |
| **Reviews** | Saravanakumar's PR (`retriever.py`) |

**Understand:** each `### x.y Title` clause becomes one chunk with id `POLICY-x.y`. The text that gets embedded is
*policy name + section + title + body*. Embeddings are normalised, so a dot product equals cosine similarity.
Everything is stored in Chroma with metadata (policy, section, clause).

**Your own change (pick one):**
- **A.** Add a 4th synthetic policy, `data/policies/home_safenest.md` (HOME: fire, burglary, exclusions, claims). Then
  add `HOME` to `POLICY_KEYWORDS` in `dialogue.py` and to `policy_names` in `config.py`, and write a test that a home
  question cites `HOME-x.y`.
- **B.** Experiment: write `scripts/compare_chunking.py`, which compares clause chunks with fixed 300-character chunks
  on the 12 questions in `calibrate_retrieval.py` and reports hit@1. Save the output to `evidence/chunking_comparison.txt`.

**Video (≈ 4 min):** run `python -m insurebot.ingest` → explain `chunk_policy` → show one chunk and its metadata →
show your new policy or experiment result → your challenge.

**Viva:** Why chunk by clause and not by fixed size? What does `normalize_embeddings=True` do? What happens if the index is empty?

---

## Member 2 — Saravanakumar R (2025AB05148) · Semantic retrieval & hybrid re-rank (L6)

| | |
|---|---|
| **Owns** | `src/insurebot/retriever.py` → `clean_query`, `terms`, `Retriever.search`, `infer_policy`; `scripts/calibrate_retrieval.py`; thresholds in `config.py` |
| **Tests** | UC1, UC4, NT2, NT3 |
| **Reviews** | Gokul's PR (`generator.py`) |

**Understand:** a question goes through three steps. First, policy names are removed from it. Then dense cosine search
runs in Chroma, filtered by policy. Finally a keyword-overlap bonus is added (+0.10 × the share of query words found in
the clause). A result below 0.45 means "no evidence". `infer_policy` asks the user to clarify if the best two policies
score within 0.06 of each other.

**Your own change:** fix the known miss *"Is a tyre puncture covered?"*, which should find MOTOR §2.6 (flat-tyre
support). Add a small synonym map (`puncture → flat tyre`, `luggage → baggage`, `car → vehicle`) used inside
`clean_query`/`terms`. Re-run `scripts/calibrate_retrieval.py > evidence/retrieval_calibration.txt` and add a test
for the tyre question. Check that NT2 and NT3 still refuse.

**Video:** show `--debug` scores for a question → explain the hybrid score → show the calibration table before and
after your fix → your challenge.

**Viva:** Why remove policy names from the query? How was 0.45 chosen? Dense retrieval vs keyword retrieval: what does each miss?

---

## Member 3 — Gokul S (2025AB05189, coordinator) · Grounded generation & citations (L7–L8)

| | |
|---|---|
| **Owns** | `src/insurebot/generator.py` → `ExtractiveGenerator`, `SYSTEM_PROMPT`, `build_messages`, `LLMGenerator`, `validate_citations` |
| **Tests** | `test_citation_validator_rejects_ungrounded_output`, `test_llm_failure_falls_back_to_extractive`, UC5 |
| **Reviews** | Lakshman's PR (`dialogue.py`) |

**Understand:** in extractive mode, the bot picks the sentences of the retrieved clauses closest to the question and
appends `[POLICY §x.y]`. LLM mode uses a strict prompt (only use the context, cite every claim). Its output is rejected
if it has no citation or cites a clause that wasn't retrieved; the extractive answer is then used instead.

**Your own change:** run LLM mode for real. Install Ollama, run `ollama pull qwen2.5:1.5b-instruct`, then
`LLM_BACKEND=openai_compat python scripts/run_scenarios.py`. Copy the transcripts to `evidence/transcripts_llm/` and
write `evidence/extractive_vs_llm.md`: for UC1–UC5, how the two answers differ and whether any were rejected or fell back.
Optional code change: log the rejection reason in the answer trace or add a word-count check.

**Video:** show an extractive answer → the LLM answer for the same question → a rejected or fallback case → your challenge.

**Viva:** How do you stop the LLM from hallucinating here? What does `validate_citations` check? Why is temperature 0?

---

## Member 4 — Lakshman Kumar Gupta (2025AA05915) · Dialogue manager, guardrails & UI (L1–L3)

| | |
|---|---|
| **Owns** | `src/insurebot/dialogue.py` → `DialogueState`, `_handle`, `_route`, `_rewrite_follow_up`, `_show_source`; `guardrails.py`; `cli.py`; `web.py`; `scripts/run_scenarios.py` |
| **Tests** | UC2, UC3, NT1, NT4, NT5, NT6, `test_context_is_retained_across_turns`, `test_reset_clears_state` |
| **Reviews** | Raju's PR (`ingest.py`) |

**Understand:** each turn the bot validates the input, routes the intent, and reads the state (active policy, last
topic, pending question). It rewrites follow-ups ("that" → last topic), decides the scope (or asks which policy),
retrieves, answers, and writes the state back. The state lives outside the model.

**Your own change:** follow-ups without a pronoun are not handled today. Example: *"and the limit?"* after an ambulance
question. Extend `_rewrite_follow_up` so a short follow-up starting with *and / what about* and having no clear topic
gets the last topic added. Add a test (`UC6` in `scenarios.py`), then regenerate the evidence with
`python scripts/run_scenarios.py`.

**Video:** Streamlit UI with the state panel → UC2 (the "that" follow-up) and UC3 (clarification) → NT1 / NT4
guardrails → your new follow-up working → your challenge.

**Viva:** What is kept in state between turns, and where is it read and written? Why rule-based routing instead of the
LLM? How is PII handled?

---

## Video plan (12–20 min, one recording, everyone on voice)

| Time | Who | Content |
|---|---|---|
| 0:00–2:30 | Gokul | Problem, P27 calculation, architecture diagram, repo layout, app startup |
| 2:30–6:30 | Raju | Ingestion and indexing |
| 6:30–10:30 | Saravanakumar | Retrieval, hybrid scores, calibration |
| 10:30–14:30 | Gokul | Grounded answers, citations, LLM vs extractive |
| 14:30–18:30 | Lakshman | Dialogue state, guardrails, Streamlit |
| 18:30–19:30 | Gokul | Test results (`pytest -v`), limitations, close |

Write down your real start and end times after recording; they go into the report.
