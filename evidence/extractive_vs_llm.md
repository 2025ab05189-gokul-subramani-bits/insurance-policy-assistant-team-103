# Experiment: extractive vs LLM answer generation (M3, Gokul S)

**Question.** Should the grounded generator (L7–L8) use a local LLM instead of the extractive generator?

**Setup.** The same 12 scenarios (UC1–UC6, NT1–NT6) were run with three generators. Retrieval, dialogue and guardrails
were unchanged.

| Generator | How it answers |
|---|---|
| Extractive (default) | Copies the retrieved clause text verbatim and adds the citation |
| LLM `qwen2.5:1.5b-instruct` | Ollama, OpenAI-compatible API, temperature 0, `SYSTEM_PROMPT` + retrieved clauses |
| LLM `qwen2.5:3b-instruct` | Same as above, larger model |

Every LLM answer goes through `validate_citations`. The answer is rejected, and the extractive answer is used instead,
if it has no `[POLICY §x.y]` citation, cites a clause that was not retrieved, or says the information is not in context.

## Results

| Metric | Extractive | LLM 1.5B | LLM 3B |
|---|---|---|---|
| Scenarios passed (final output) | 12 / 12 | 12 / 12 | 12 / 12 |
| Answering turns where the LLM text was accepted | – | **2 / 12** | **9 / 12** |
| Rejected: no citation | – | 8 | 1 |
| Rejected: invented citation (clause not retrieved) | – | 2 | 0 |
| Rejected: model said "not in context" (wrongly) | – | 0 | 2 |
| Avg latency per answering turn (excl. warm-up turn) | 16 ms | 623 ms | 821 ms |

All scenarios pass in every mode because rejected LLM answers fall back to the extractive answer, so the user never
sees an uncited or wrongly cited answer.

### Per-turn detail (answering turns only)

| Turn | Extractive ms | 1.5B result | 1.5B ms | 3B result | 3B ms |
|---|---|---|---|---|---|
| UC1.1 | 27391* | fallback: no citation | 9890* | fallback: said not in context | 14090* |
| UC2.1 | 12 | fallback: no citation | 809 | LLM accepted | 1134 |
| UC2.2 | 12 | fallback: no citation | 739 | LLM accepted | 982 |
| UC2.3 | 13 | LLM accepted | 576 | LLM accepted | 1011 |
| UC3.2 | 14 | fallback: no citation | 724 | fallback: no citation | 1448 |
| UC4.1 | 15 | fallback: invented citation | 387 | LLM accepted | 624 |
| UC4.2 | 16 | LLM accepted | 770 | LLM accepted | 610 |
| UC5.1 | 17 | fallback: no citation | 784 | fallback: said not in context | 378 |
| UC5.2 | 16 | fallback: invented citation | 598 | LLM accepted | 1056 |
| UC6.1 | 18 | fallback: no citation | 830 | LLM accepted | 451 |
| UC6.2 | 17 | fallback: no citation | 388 | LLM accepted | 710 |
| NT6.1 | 21 | fallback: no citation | 251 | LLM accepted | 622 |

\* First turn of the run includes loading the embedding model / LLM (warm-up); excluded from the averages.

### Example (UC2.1 "Is maternity covered under the health plan?")

Extractive:

> Maternity expenses for normal or caesarean delivery are covered up to INR 50,000 per policy year, only after a
> waiting period of 36 months of continuous coverage. A maximum of two deliveries is covered during the lifetime of
> the policy. [HEALTH §2.6]

LLM 3B:

> Yes, maternity is covered under the health plan. Coverage for maternity expenses up to INR 50,000 per policy year
> is available after a 36-month waiting period. [HEALTH §2.6]

The LLM answer is more conversational ("Yes, …") but **drops the "maximum of two deliveries" condition**. In an
insurance context, a missing condition can mislead the user.

## Conclusion

* A small local LLM does not reliably follow the citation format: the 1.5B model failed in 10 of 12 turns and twice
  invented a clause number. The citation validator caught all of these.
* The 3B model is much better (9 of 12 accepted) but is about 50× slower than extractive and can leave out policy
  conditions.
* **Decision:** keep the extractive generator as the default for Phase I (exact wording, always cited, ~16 ms).
  The LLM backend stays optional (`LLM_BACKEND=openai_compat`), always behind `validate_citations` with extractive
  fallback. Phase II idea: use the LLM only to add a one-line plain-English summary above the verbatim clause.

## Reproduce

```bash
brew install ollama
ollama serve                      # in a separate terminal
ollama pull qwen2.5:3b-instruct
LLM_BACKEND=openai_compat LLM_MODEL=qwen2.5:3b-instruct python scripts/run_scenarios.py
```

The 3B transcripts are in `evidence/transcripts_llm/`; the per-turn results are in `evidence/test_results_llm.md`.
(`run_scenarios.py` writes to `evidence/transcripts/`; those files were moved to `transcripts_llm/` and the extractive
evidence was restored.)
