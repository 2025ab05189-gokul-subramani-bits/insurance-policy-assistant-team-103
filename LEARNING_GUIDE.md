# Learning guide — how to reverse-engineer and rebuild this project yourself

The assignment says blind copying from AI tools loses marks, and every member must explain their own code
in the video or a viva. Use this repo as a **reference**: read it, run it, then rebuild each piece in your own style.

## Rebuild order (each step runs on its own)

| Step | Build | Read first | Check yourself |
|---|---|---|---|
| 1 | Write your own synthetic policy docs (change insurer, numbers, clauses) | `data/policies/*.md` | Every clause has `### x.y Title` |
| 2 | Clause chunker | `ingest.py::chunk_policy` | Print chunks; count = number of `###` headings |
| 3 | Embed + Chroma index | `ingest.py::build_index`, `get_collection` | `python -m insurebot.ingest` prints the count |
| 4 | Search + print scores | `retriever.py::search` | Try 10 questions; write down scores (relevant vs irrelevant) |
| 5 | Extractive answer + citation | `generator.py::ExtractiveGenerator` | Answer always ends with `[POLICY §x.y]` |
| 6 | Single-turn loop (no state) | `dialogue.py::_handle` steps 1, 6, 7 | Works for UC1 |
| 7 | Add `DialogueState` + follow-up rewrite | `DialogueState`, `_rewrite_follow_up` | UC2: "that" becomes the last topic |
| 8 | Add clarification + pending question | `infer_policy`, `pending_question` | UC3 asks, then resumes |
| 9 | Guardrails | `guardrails.py` | NT1, NT4, NT5, NT6 |
| 10 | Tests + scenario runner + evidence | `tests/`, `scripts/run_scenarios.py` | `pytest -v` is green |
| 11 | (Optional) LLM mode | `generator.py::LLMGenerator`, `SYSTEM_PROMPT` | Wrong citations are rejected and the fallback kicks in |

## Concepts you must be able to explain (viva questions)
1. **Why clause-level chunking** rather than fixed-size chunks? (citation anchors, self-contained rules)
2. **What is cosine similarity**, and why `normalize_embeddings=True`?
3. **Why a threshold**, and how was 0.45 chosen? → `evidence/retrieval_calibration.txt`
4. **Why strip policy names from the query?** → NT3 went from 0.384 to 0.171 (false answer → correct refusal)
5. **Hybrid re-rank:** what the keyword bonus does and why it fixed UC5.2 (§3.4 vs §2.4)
6. **State lives outside the model** — which fields are read and written in each turn (`docs/architecture.md` state table)
7. **How the LLM is kept grounded:** prompt rules + `validate_citations` + extractive fallback
8. **Why the LLM never controls the flow** (rule-based router → predictable and testable)

## Real bugs found during development (good "technical challenge" material)
* **UC5.2 wrong top clause:** the dense-only retriever ranked §3.4 *Unattended Baggage* (0.480) above
  §2.4 *Baggage Loss and Delay* (0.476) for "checked-in baggage is delayed". Fixed with a keyword-overlap re-rank.
* **NT3 hallucination risk:** "Does the travel policy cover my pet dog's vet bills?" scored 0.384 (> 0.35 threshold),
  so the bot quoted §2.1 Emergency Medical. Cause: the words "travel policy cover" matched every clause. Fixed by removing
  policy names before embedding (scope is already handled by the metadata filter) and re-tuning the threshold.
* **Frozen dataclass:** the tests couldn't monkeypatch `Settings` (FrozenInstanceError), so it was made mutable.
* **Python 3.14:** some ML wheels are missing → use Python 3.11.

## Known limitations (observed, keep honest)
* "Is a tyre puncture covered?" does **not** find MOTOR §2.6 (flat-tyre support in the roadside add-on): the vocabulary
  gap ("puncture" vs "flat-tyre") is a semantic-retrieval miss → `evidence/retrieval_calibration.txt` row X2.
* Policy detection is keyword-based ("car" → MOTOR); a word like "hospital" alone does not pick a policy.
* Follow-up rewriting only handles pronouns (it/that/this…) in short questions.
* UC2.2 answers the waiting-period question from §2.6 only; it does not also mention §3.1's 30-day initial wait.
* Extractive mode quotes sentences rather than simplifying the language.
* No memory across sessions; English only; three small synthetic policies.
