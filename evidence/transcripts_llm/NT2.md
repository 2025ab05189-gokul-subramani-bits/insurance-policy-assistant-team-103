# NT2 — Out-of-domain request is refused
_Run: 2026-12-10 21:51:52 · backend: openai_compat · session: 1cc8ab37_  
_Lessons: negative/edge test_

## Turn 1
**User:** "What's the weather in Chennai today?"

**Bot:**

```text
That is outside what I can help with. I only explain the sample health, motor and travel insurance policies. Type 'help' for examples.
```
| field | value |
|---|---|
| intent | `no_evidence` (expected `no_evidence`) |
| citations | `[]` (expected first `-`) |
| retrieval query | `What's the weather in Chennai today?` |
| top hits (clause, hybrid score) | `[('HEALTH-1.3', 0.119), ('HEALTH-1.1', 0.1116), ('MOTOR-2.3', 0.1078), ('TRAVEL-1.2', 0.1053), ('MOTOR-3.4', 0.1004)]` |
| state before → after (active_policy) | `None` → `None` |
| last_topic after | `None` |
| generator | `-`  |
| latency | 6.6 ms |
| result | **PASS** |
