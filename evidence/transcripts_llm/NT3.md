# NT3 — In-domain but not in documents -> no hallucination
_Run: 2026-12-10 21:51:52 · backend: openai_compat · session: 88fbeabc_  
_Lessons: negative/edge test_

## Turn 1
**User:** "Does the travel policy cover my pet dog's vet bills?"

**Bot:**

```text
I could not find wording about that in the GlobeGuard International Travel Policy, so I won't guess. Try rephrasing, or ask about coverage, exclusions, waiting periods or claims.
```
| field | value |
|---|---|
| intent | `no_evidence` (expected `no_evidence`) |
| citations | `[]` (expected first `-`) |
| retrieval query | `Does the travel policy cover my pet dog's vet bills?` |
| top hits (clause, hybrid score) | `[('TRAVEL-2.1', 0.1912), ('TRAVEL-2.4', 0.1753), ('TRAVEL-3.1', 0.1727), ('TRAVEL-2.3', 0.1454)]` |
| state before → after (active_policy) | `None` → `TRAVEL` |
| last_topic after | `None` |
| generator | `-`  |
| latency | 5.6 ms |
| result | **PASS** |
