# UC5 — Exclusion explanation with follow-up in the same policy
_Run: 2026-12-10 21:51:49 · backend: openai_compat · session: dab404e9_  
_Lessons: L1-L3, L6, L7-L8_

## Turn 1
**User:** 'Am I covered for injuries from scuba diving on my trip abroad?'

**Bot:**

```text
**GlobeGuard International Travel Policy — §3.2 Adventure Sports**
Injuries from adventure sports such as skydiving, bungee jumping, scuba diving deeper than 30 metres and mountaineering above 4,500 metres are excluded unless the Adventure Sports add-on is purchased. [TRAVEL §3.2]
Also relevant — §2.1 Emergency Medical Expenses: Emergency medical and hospitalisation expenses abroad are covered up to USD 100,000 per trip, including physician fees, hospital charges and prescribed medicines. [TRAVEL §2.1]

ℹ️ Informational only — based on sample policy wording. This is not advice; the insurer's final policy document prevails.
```
| field | value |
|---|---|
| intent | `answer` (expected `answer`) |
| citations | `['TRAVEL-3.2', 'TRAVEL-2.1']` (expected first `TRAVEL-3.2`) |
| retrieval query | `Am I covered for injuries from scuba diving on my trip abroad?` |
| top hits (clause, hybrid score) | `[('TRAVEL-3.2', 0.605), ('TRAVEL-2.1', 0.5716), ('TRAVEL-2.2', 0.4758), ('TRAVEL-3.1', 0.4483)]` |
| state before → after (active_policy) | `None` → `TRAVEL` |
| last_topic after | `Adventure Sports` |
| generator | `extractive` ['LLM output rejected (model reported not in context); used extractive fallback'] |
| latency | 377.6 ms |
| result | **PASS** |

## Turn 2
**User:** 'What if my checked-in baggage is delayed?'

**Bot:**

```text
If your checked-in baggage is delayed by more than 12 hours, you are covered up to USD 100 for emergency purchases. [TRAVEL §2.4]

ℹ️ Informational only — based on sample policy wording. This is not advice; the insurer's final policy document prevails.
```
| field | value |
|---|---|
| intent | `answer` (expected `answer`) |
| citations | `['TRAVEL-2.4']` (expected first `TRAVEL-2.4`) |
| retrieval query | `What if my checked-in baggage is delayed?` |
| top hits (clause, hybrid score) | `[('TRAVEL-2.4', 0.5756), ('TRAVEL-3.4', 0.5129), ('TRAVEL-2.6', 0.4645), ('TRAVEL-3.1', 0.2286)]` |
| state before → after (active_policy) | `TRAVEL` → `TRAVEL` |
| last_topic after | `Baggage Loss and Delay` |
| generator | `openai_compat`  |
| latency | 1056.4 ms |
| result | **PASS** |
