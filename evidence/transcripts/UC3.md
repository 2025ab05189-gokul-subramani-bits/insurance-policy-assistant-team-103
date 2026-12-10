# UC3 — Ambiguous question -> clarification -> resumed answer
_Run: 2026-12-09 17:21:40 · backend: extractive · session: f98ad68c_  
_Lessons: L1-L3 (goal-directed decision), L6_

## Turn 1
**User:** 'How much is the deductible on a claim?'

**Bot:**

```text
This topic appears in more than one policy (MOTOR, TRAVEL). Which policy do you mean — health, motor or travel?
```
| field | value |
|---|---|
| intent | `clarify` (expected `clarify`) |
| citations | `[]` (expected first `-`) |
| retrieval query | `How much is the deductible on a claim?` |
| top hits (clause, hybrid score) | `[('MOTOR-4.3', 0.6267), ('TRAVEL-4.3', 0.6104), ('MOTOR-4.4', 0.5043), ('MOTOR-5.1', 0.491), ('MOTOR-2.4', 0.4863)]` |
| state before → after (active_policy) | `None` → `None` |
| last_topic after | `None` |
| generator | `-`  |
| latency | 7.8 ms |
| result | **PASS** |

## Turn 2
**User:** 'motor'

**Bot:**

```text
**DriveSafe Private Car Package Policy — §4.3 Compulsory Deductible**
A compulsory deductible of INR 1,000 for cars up to 1500 cc and INR 2,000 for cars above 1500 cc applies to every own-damage claim. [MOTOR §4.3]

ℹ️ Informational only — based on sample policy wording. This is not advice; the insurer's final policy document prevails.
```
| field | value |
|---|---|
| intent | `answer` (expected `answer`) |
| citations | `['MOTOR-4.3']` (expected first `MOTOR-4.3`) |
| retrieval query | `How much is the deductible on a claim?` |
| top hits (clause, hybrid score) | `[('MOTOR-4.3', 0.6267), ('MOTOR-4.4', 0.5043), ('MOTOR-5.1', 0.491), ('MOTOR-2.4', 0.4863)]` |
| state before → after (active_policy) | `None` → `MOTOR` |
| last_topic after | `Compulsory Deductible` |
| generator | `extractive`  |
| latency | 12.6 ms |
| result | **PASS** |
