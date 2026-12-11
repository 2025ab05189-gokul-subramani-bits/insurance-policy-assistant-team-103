<div class="cover">

# Insurance Policy Explanation Assistant

## Project P27 · Assignment 1 — Phase I: Core Implementation

{{COURSE}}

| | |
|---|---|
| **Group ID** | {{GROUP_ID}} |
| **Project** | P27 — Insurance Policy Explanation Assistant |
| **GitHub repository** | {{GITHUB_URL}} (tag `assignment-1`) |
| **Microsoft Stream** | {{STREAM_URL}} |
| **Report generated** | {{BUILD_DATE}} |

### Group members

{{MEMBERS_TABLE}}

### Project allotment computation

{{ALLOTMENT}}

</div>

# 1. Abstract and objective

Insurance policy wordings are long and written in legal language, so policyholders find it hard to locate what is
covered, what is excluded and how to make a claim. Generic chatbots answer such questions from model memory and may
invent coverage details, which is risky in insurance.

We built a Python conversational assistant that explains three **synthetic sample policies** (health, motor, travel).
Each numbered clause is indexed as one chunk in a **Chroma** vector store using **sentence-transformer embeddings**
(L6). For every question the assistant retrieves the most relevant clauses, checks that the evidence is strong
enough, and answers **only from those clauses with explicit `[POLICY §clause]` citations** (L7–L8). A rule-based
dialogue manager (L1–L3) keeps conversation state: the active policy, the last topic for follow-up questions, a
pending question during clarification, and the last citations for "show source". It also validates input and output.

**Measured result (this build):** {{PASS_SUMMARY}}; median per-turn latency {{MEDIAN_LATENCY}} ms in extractive mode
on a laptop CPU (after model load).

**Objective:** give accurate, source-cited, informational-only explanations of policy wording in a multi-turn
conversation, and refuse to guess when the documents do not contain the answer.

# 2. Problem statement, scope, lesson mapping, requirements and use cases

## 2.1 Problem statement

* **(a) Domain and problem:** Retail insurance. Policyholders cannot quickly find and understand the specific clause
  that answers their question, and ungrounded chatbots can hallucinate coverage.
* **(b) Intended users:** policyholders and prospective buyers reading a policy; front-line support staff who need the
  exact clause quickly.
* **(c) Why a conversational interface:** these questions come with natural follow-ups ("is maternity covered?" →
  "is there a waiting period for that?" → "show me the clause"). A stateful dialogue avoids re-stating the policy and
  topic every time and can ask for clarification when a question is ambiguous.
* **(d) In scope:** explaining coverage, exclusions, limits, waiting periods, claim procedures and cancellation terms
  of three synthetic policies; clarification of ambiguous questions; showing source text.
  **Out of scope:** personal advice (buy/choose/claim approval), premium quotes, real customer data, filing claims,
  languages other than English, policies not in the index.
* **(e) Measurable success criteria**

| # | Criterion | Target | Achieved (this build) |
|---|---|---|---|
| S1 | Top-1 citation accuracy on use-case turns | ≥ 90 % | {{S1}} |
| S2 | Answers with ≥ 1 citation that points to a retrieved clause | 100 % | {{S2}} |
| S3 | Negative tests (out-of-domain / not-in-document / injection / advice) handled without a fabricated answer | 100 % | {{S3}} |
| S4 | Follow-ups resolved from state (rewritten query visible in trace) | UC2 turn 2 | {{S4}} |
| S5 | Median latency, extractive mode | < 500 ms | {{MEDIAN_LATENCY}} ms |

## 2.2 Lesson mapping (L1–L8) and the two selected capabilities

| Lesson | Applied in | Evidence |
|---|---|---|
| L1 Conversational & agentic foundations | Goal-directed per-turn loop: validate → route → decide → act → respond | `dialogue.py::_handle` |
| L2 LLM foundations / controlled outputs | Constrained system prompt, temperature 0, word limit, mandatory citation format, disclaimer | `generator.py::SYSTEM_PROMPT`, `guardrails.finalize_output` |
| L3 System architecture & conversation state | `DialogueState` outside the model; explicit read/write points; sliding history window; JSONL traces | `dialogue.py`, §3 |
| L4 Tools / function calling | Not selected | — |
| L5 Memory | Not selected as a capability (short-term state is part of L3) | — |
| **L6 Semantic retrieval** ✅ | Clause chunking, embeddings, Chroma cosine search, metadata filter, hybrid re-rank, policy inference | `ingest.py`, `retriever.py` |
| **L7–L8 Grounded RAG** ✅ | Retrieval → evidence threshold → cited answer; LLM citation validation + extractive fallback; show source | `generator.py`, `dialogue.py` |

**Why L6 and L7–L8 fit this domain:** what makes an insurance assistant useful is *what the document says*, so
answers must be retrieved and cited, not generated from model memory. Semantic search maps lay wording ("my car was
stolen") to legal wording ("theft… FIR within 24 hours"); grounding and citations make every answer verifiable.

**Possible Phase II enhancement (plan only — not implemented or claimed):** automatic RAG evaluation of
faithfulness and answer relevance on a labelled question set, a cross-policy coverage-comparison tool, and role-aware
access with audit logging (L9–L16).

## 2.3 Functional requirements and constraints

| ID | Requirement | Implemented in |
|---|---|---|
| FR1 | Answer coverage, exclusion and claims questions with clause citations | `retriever.py`, `generator.py` |
| FR2 | Keep the active policy and topic across turns | `DialogueState` |
| FR3 | Ask for clarification when a question matches several policies, then resume it | `infer_policy`, `pending_question` |
| FR4 | "show source" returns the full clause text of the previous answer | `_show_source` |
| FR5 | Refuse out-of-domain, not-in-document and advice requests | `_no_evidence`, `is_advice_request` |
| FR6 | Validate input; mask PII; block prompt injection | `guardrails.check_input` |
| FR7 | Run fully offline by default; LLM optional | `config.llm_backend` |

**Constraints:** synthetic data only; no secrets in the repository; CPU-only laptop; English only.

## 2.4 Use-case table

| ID | Task goal | User input & prior context | Expected system operation | Expected response | Success condition | Lessons |
|---|---|---|---|---|---|---|
| UC1 | Check a coverage item | "Does the health policy cover maternity expenses?" (no context) | Detect HEALTH → write state; retrieve within HEALTH; threshold passes; cited answer | INR 50,000 limit, 36-month wait [HEALTH §2.6] | first citation = HEALTH-2.6 | L1–L3, L6, L7–L8 |
| UC2 | Multi-turn follow-ups | T1 maternity; T2 "Is there a waiting period for that?"; T3 "What about cosmetic surgery?"; T4 "Show me the source" | T2 reads `last_topic` and rewrites "that" → "Maternity Benefit"; T3 reuses `active_policy`; T4 reads `last_citations` | T2 36 months [§2.6]; T3 exclusion [§4.1]; T4 full §4.1 text | expected citation every turn; rewritten query in trace | L3, L6, L7–L8 |
| UC3 | Resolve an ambiguous question | "How much is the deductible on a claim?" (no policy) → "motor" | `infer_policy` finds MOTOR and TRAVEL close → asks; writes `pending_question`; next turn resumes it | clarification, then INR 1,000 / 2,000 [MOTOR §4.3] | intent `clarify` → answer MOTOR-4.3 | L1–L3, L6 |
| UC4 | Infer the policy, then switch | "My car was stolen. How soon must I inform…?" → "For the travel policy, within how many days must I submit a claim?" | T1 infers MOTOR from retrieval; T2 explicit switch → state = TRAVEL | 48 h / FIR 24 h [MOTOR §4.1]; 30 days [TRAVEL §4.2] | both citations correct; state switch in trace | L1–L3, L6, L7–L8 |
| UC5 | Exclusion + same-policy follow-up | "Am I covered for injuries from scuba diving on my trip abroad?" → "What if my checked-in baggage is delayed?" | T1 infers TRAVEL; T2 reuses TRAVEL from state | excluded unless add-on [TRAVEL §3.2]; USD 100 after 12 h [TRAVEL §2.4] | both citations correct | L6, L7–L8 |

# 3. Architecture, goal/action loop and conversation state

{{ARCHITECTURE}}

# 4. Implementation details (with code)

The whole application is group-written Python ({{LOC}} lines of application code, plus {{TEST_LOC}} lines of tests). External libraries are used only for
embeddings (sentence-transformers), vector storage (Chroma), the web UI (Streamlit) and testing (pytest).

## 4.1 L1–L3: conversation workflow, controlled outputs, state

**Per-turn state.** All conversation state lives outside the model, so the same logic works with or without an LLM:

{{CODE:src/insurebot/dialogue.py::DialogueState}}

**Intent routing.** Intents are matched with transparent rules (exit, reset, help, greeting, list, show_source,
otherwise question), so control flow is predictable and testable:

{{CODE:src/insurebot/dialogue.py::InsuranceAssistant._route}}

**Follow-up rewriting (READ `last_topic`).** A short follow-up containing a pronoun is rewritten with the title of the
last answered clause, e.g. "Is there a waiting period for that?" → "Is there a waiting period for Maternity Benefit?".
Elliptical follow-ups without a pronoun ("And the limit?", "What about the waiting period?") are also resolved, unless
the user names a new subject (added by M4, UC6):

{{CODE:src/insurebot/dialogue.py::InsuranceAssistant._rewrite_follow_up}}

**Session persistence (M4).** The state is saved per session as JSON, so a conversation can be resumed later with
`python -m insurebot.cli --session <id>`:

{{CODE:src/insurebot/dialogue.py::DialogueState.load}}

**Input validation.** Empty, over-long and symbol-only input and prompt-injection attempts are rejected; e-mail,
phone, Aadhaar-like and policy numbers are masked before any processing:

{{CODE:src/insurebot/guardrails.py::check_input}}

## 4.2 Capability 1 — L6 semantic retrieval

**Structure-aware chunking.** One chunk per numbered clause keeps every rule intact and gives a precise citation anchor:

{{CODE:src/insurebot/ingest.py::chunk_policy}}

**Search with metadata filter and hybrid re-rank.** Policy names are removed from the query (scope is already handled by
the Chroma `where` filter), then dense cosine scores get a small keyword-overlap bonus:

{{CODE:src/insurebot/retriever.py::Retriever.search}}

**Policy inference / ambiguity detection** (drives the clarification in UC3):

{{CODE:src/insurebot/retriever.py::Retriever.infer_policy}}

**Calibration experiment** (`scripts/calibrate_retrieval.py`). Raw dense retrieval compared with cleaned query + hybrid
re-rank; this was used to choose `MIN_SIMILARITY = 0.45`:

```text
{{FILE:evidence/retrieval_calibration.txt}}
```

With the hybrid score, answerable questions score ≥ 0.52 and unanswerable ones ≤ 0.38, so a threshold of 0.45
separates them. Row X2 ("tyre puncture") is a remaining semantic miss, listed under limitations.

**Chunking experiment** (`scripts/compare_chunking.py`, M1 Raju Challoju). Clause-level chunks were compared with
fixed-size chunks (300 characters, 50 overlap) on 14 questions with known gold clauses, using dense similarity only:

```text
{{FILE:evidence/chunking_comparison.txt}}
```

Both strategies reach the same hit@1 (13/14), but a fixed-size chunk spans about 3 clauses on average, so an answer
could not cite one exact clause. Clause-level chunking keeps the same retrieval quality and gives one precise citation
per answer, which the grounded generator (L7–L8) depends on. The shared miss (baggage delay → TRAVEL-3.4) is a
dense-only ranking error; in the full system the hybrid keyword re-rank fixes it (§6.5, UC5 turn 2).

## 4.3 Capability 2 — L7–L8 grounded answer generation

**Extractive generator (default).** It selects the sentences of the retrieved clauses closest to the question and
attaches citations. It cannot introduce facts that are not in the documents:

{{CODE:src/insurebot/generator.py::ExtractiveGenerator.generate}}

**LLM prompt (optional back-end).** Controlled-output rules for any OpenAI-compatible model:

{{CODE:src/insurebot/generator.py::SYSTEM_PROMPT}}

**Citation validation and fallback.** LLM output is rejected if it has no citations, cites a clause that was not
retrieved, or reports NOT_IN_CONTEXT; the extractive answer is used instead:

{{CODE:src/insurebot/generator.py::validate_citations}}

**Grounding gate in the dialogue manager.** If no clause reaches the threshold the assistant refuses rather than
guessing (NT3):

{{CODE:src/insurebot/dialogue.py::InsuranceAssistant._no_evidence}}

**Experiment: extractive vs local LLM** (M3 Gokul S, `evidence/extractive_vs_llm.md`). The same 12 scenarios were run
with the extractive generator and with a local LLM through Ollama (`qwen2.5` 1.5B and 3B, temperature 0). Retrieval,
dialogue and guardrails were unchanged; every LLM answer passed through `validate_citations`.

| Metric | Extractive | LLM 1.5B | LLM 3B |
|---|---|---|---|
| Scenarios passed (final output) | 12 / 12 | 12 / 12 | 12 / 12 |
| Answering turns where the LLM text was accepted | – | 2 / 12 | 9 / 12 |
| Rejected: no citation | – | 8 | 1 |
| Rejected: invented citation (clause not retrieved) | – | 2 | 0 |
| Rejected: model wrongly said "not in context" | – | 0 | 2 |
| Average latency per answering turn (excl. warm-up) | 16 ms | 623 ms | 821 ms |

The small model often ignored the citation format and twice cited a clause that was never retrieved; the validator
caught every case and fell back to the extractive answer, so no ungrounded answer reached the user. The 3B model was
more fluent but dropped a policy condition (UC2.1 omitted "a maximum of two deliveries"). **Decision:** extractive stays
the default for Phase I (exact wording, always cited, ~16 ms); the LLM back-end stays optional and always validated.
Full per-turn results and LLM transcripts: `evidence/extractive_vs_llm.md`, `evidence/transcripts_llm/`.

# 5. Executed scenarios (real, unedited outputs)

All transcripts below were produced by `python scripts/run_scenarios.py` against the running application (real
embeddings, real Chroma index). Each turn also shows the trace: the retrieval query after rewriting, the top clauses
with their hybrid scores, the state before and after, and the latency. Raw JSONL logs are in `evidence/logs/`.

## 5.1 Screenshots of the running application

{{SCREENSHOTS}}

## 5.2 Transcripts

{{TRANSCRIPTS:UC1,UC2,UC3,UC4,UC5}}

# 6. Test plan, results and limitations

## 6.1 Test plan

* **Functional tests (6):** UC1–UC6, covering both capabilities (L6 retrieval, L7–L8 grounded citations) and context
  continuity (UC2, UC3, UC6 elliptical follow-up).
* **Negative / edge tests (6):** NT1 prompt injection, NT2 out-of-domain, NT3 in-domain but not in the documents
  (hallucination check), NT4 advice request, NT5 empty input + "show source" without context, NT6 PII masking.
* **Failure-path tests:** LLM endpoint unreachable → extractive fallback; empty or missing index → clear setup error.
* **Unit tests:** chunking, input rules, PII masking, advice detection, citation validator, follow-up rewriting
  (pronoun and elliptical), session save/resume.

## 6.2 Scenario results (per turn)

{{FILE:evidence/test_results.md|strip_h1}}

## 6.3 Automated test run (pytest)

```text
{{PYTEST}}
```

## 6.4 Negative-test transcripts

{{TRANSCRIPTS:NT1,NT2,NT3,NT4,NT5,NT6}}

## 6.5 Unsuccessful behaviour observed during development

The first execution of the scenarios gave **9/11 PASS**. Two real failures were found, diagnosed and fixed:

| Test | Observed failure | Root cause | Fix | After fix |
|---|---|---|---|---|
| UC5 turn 2 "What if my checked-in baggage is delayed?" | Top clause was TRAVEL §3.4 *Unattended Baggage* (0.480) instead of §2.4 *Baggage Loss and Delay* (0.476) | Dense-only ranking; both clauses mention baggage | Keyword-overlap re-rank (hybrid score) | §2.4 ranked first (0.576) |
| NT3 "Does the travel policy cover my pet dog's vet bills?" | Bot answered by quoting §2.1 Emergency Medical (score 0.384 > threshold 0.35) | "travel policy cover" matches every clause and inflates similarity | Remove policy names from the query before embedding; re-tune threshold to 0.45 | Score 0.191 → correct "not found" refusal |

## 6.6 Limitations and known failure modes

* **Semantic vocabulary gap:** "Is a tyre puncture covered?" does not retrieve MOTOR §2.6 (flat-tyre support in the
  roadside add-on); see calibration row X2.
* **Keyword-based policy detection:** "car" → MOTOR works, but an implicit reference such as "hospital" alone does not
  select a policy; inference by retrieval then decides.
* **Follow-up rewriting** is rule-based: it handles pronouns (it/that/this…) and elliptical starts ("and…",
  "what about…") in short questions, but not longer or indirect references to an earlier topic. A bare one-word
  follow-up such as "limit" (without "and" / "what about") is not attached to the last topic; this was seen in the demo
  video, where the bot answered that it could not find the wording.
* **Partial answers:** UC2 turn 2 answers the waiting-period question from §2.6 only and does not also mention the
  general 30-day initial waiting period (§3.1).
* **Extractive style** quotes sentences rather than simplifying the language; the optional LLM mode paraphrases but
  depends on an external or local model.
* **Local LLM mode** is optional and slower (~0.6–0.8 s per answer); small models often fail the citation check and fall
  back to the extractive answer (§4.3 experiment).
* Thresholds were tuned on a small question set (12 questions); session memory keeps only the state and the last 4
  turns; English only; three small synthetic policies.

<div class="wide">

# 7. Individual contribution matrix

{{CONTRIB_TABLE}}

**Technical challenge resolved by each member**

{{CHALLENGES}}

</div>

# 8. Reproduction instructions, links and references

```bash
git clone {{GITHUB_URL}} && cd insurance-policy-assistant && git checkout assignment-1
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt && pip install -e .
cp .env.example .env                 # defaults: offline, extractive generator, no API key
python -m insurebot.ingest           # -> "Indexed 62 clauses ..."
python -m insurebot.cli --debug      # interactive chat with trace
streamlit run src/insurebot/web.py   # web UI with live state panel
python scripts/run_scenarios.py      # regenerates evidence/transcripts + test_results.md
pytest -v                            # 20 tests
```

* GitHub: {{GITHUB_URL}}
* Microsoft Stream: {{STREAM_URL}}

**References**

1. Reimers, N. & Gurevych, I. (2019). *Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks.* EMNLP.
2. Lewis, P. et al. (2020). *Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks.* NeurIPS.
3. Chroma documentation — https://docs.trychroma.com
4. sentence-transformers documentation — https://www.sbert.net
5. AIMLCZG521 Conversational AI course sessions 1–3 (foundations, LLM foundations, system architecture).

# 9. AI-tool use disclosure

{{AI_TABLE}}

All four members declare that they have read, executed and can explain the code and results credited to them, and that
no test result or screenshot in this report was fabricated: every transcript and result was produced by the scripts
named above.
