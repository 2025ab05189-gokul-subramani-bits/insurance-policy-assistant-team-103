# NT4 — Personal advice request is declined
_Run: 2026-12-10 21:51:52 · backend: openai_compat · session: e1cf5ed2_  
_Lessons: negative/edge test_

## Turn 1
**User:** 'Should I buy the health policy or the travel policy?'

**Bot:**

```text
I can't recommend whether to buy, choose or claim — that needs a licensed advisor. I can explain what a policy's wording says about coverage, exclusions, waiting periods or claims. Which clause would you like explained?
```
| field | value |
|---|---|
| intent | `advice_refusal` (expected `advice_refusal`) |
| citations | `[]` (expected first `-`) |
| retrieval query | `-` |
| top hits (clause, hybrid score) | `-` |
| state before → after (active_policy) | `None` → `None` |
| last_topic after | `None` |
| generator | `-`  |
| latency | 0.0 ms |
| result | **PASS** |
