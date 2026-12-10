# NT5 — Empty input and 'show source' with no prior context
_Run: 2026-12-09 17:21:40 · backend: extractive · session: 2cd0bb9d_  
_Lessons: negative/edge test_

## Turn 1
**User:** '   '

**Bot:**

```text
Please type a question about a sample insurance policy.
```
| field | value |
|---|---|
| intent | `invalid_input` (expected `invalid_input`) |
| citations | `[]` (expected first `-`) |
| retrieval query | `-` |
| top hits (clause, hybrid score) | `-` |
| state before → after (active_policy) | `None` → `None` |
| last_topic after | `None` |
| generator | `-`  |
| latency | 0.0 ms |
| result | **PASS** |

## Turn 2
**User:** 'show source'

**Bot:**

```text
There is no previous answer to show a source for yet. Ask a policy question first.
```
| field | value |
|---|---|
| intent | `show_source` (expected `show_source`) |
| citations | `[]` (expected first `-`) |
| retrieval query | `-` |
| top hits (clause, hybrid score) | `-` |
| state before → after (active_policy) | `None` → `None` |
| last_topic after | `None` |
| generator | `-`  |
| latency | 0.0 ms |
| result | **PASS** |
