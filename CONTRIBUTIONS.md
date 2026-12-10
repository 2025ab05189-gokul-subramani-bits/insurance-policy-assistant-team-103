# Contribution matrix

_Generated from `report/team.json` by `scripts/package_submission.py`._

| Member | BITS ID | Technical contribution | Owned files / functions | Tests owned | Experiment / review | Commit IDs | Video timestamp |
|---|---|---|---|---|---|---|---|
| <Member 1 name> | <BITS-ID-ending-5724> | Data, ingestion and indexing (L6) | data/policies/*, src/insurebot/ingest.py (chunk_policy, build_index, embed) | test_chunking_one_chunk_per_clause, test_empty_index_raises_clear_error | Chunking comparison: clause-level vs fixed-size chunks; Reviewed retriever.py | <sha1, sha2> | <mm:ss-mm:ss> |
| <Member 2 name> | <BITS-ID-ending-5148> | Semantic retrieval, hybrid re-rank, policy inference (L6) | src/insurebot/retriever.py (search, clean_query, infer_policy), scripts/calibrate_retrieval.py | UC1, UC4, NT2, NT3 | Threshold / hybrid calibration (evidence/retrieval_calibration.txt); Reviewed generator.py | <sha1, sha2> | <mm:ss-mm:ss> |
| <Member 3 name> | <BITS-ID-ending-5189> | Grounded generation and citations (L7-L8) | src/insurebot/generator.py (ExtractiveGenerator, LLMGenerator, validate_citations, SYSTEM_PROMPT) | test_citation_validator_rejects_ungrounded_output, test_llm_failure_falls_back_to_extractive, UC5 | Extractive vs LLM answers on UC1-UC5; Reviewed dialogue.py | <sha1, sha2> | <mm:ss-mm:ss> |
| <Member 4 name> | <BITS-ID-ending-5915> | Dialogue manager, state, guardrails, UI, evidence (L1-L3) | src/insurebot/dialogue.py, guardrails.py, cli.py, web.py, scripts/run_scenarios.py | UC2, UC3, NT1, NT4-NT6, test_context_is_retained_across_turns, test_reset_clears_state | Transcript and test-result evidence pack; Reviewed ingest.py | <sha1, sha2> | <mm:ss-mm:ss> |

## Technical challenge resolved

* **<Member 1 name>:** <one technical challenge you resolved, in your own words>
* **<Member 2 name>:** <e.g. NT3 false answer fixed by query cleaning + threshold 0.45>
* **<Member 3 name>:** <one technical challenge you resolved>
* **<Member 4 name>:** <one technical challenge you resolved>
