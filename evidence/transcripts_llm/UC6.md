# UC6 — Elliptical follow-up without a pronoun ('And the limit?')
_Run: 2026-12-10 21:51:51 · backend: openai_compat · session: 263e96d5_  
_Lessons: L1-L3 (context carry-over), L6, L7-L8_

## Turn 1
**User:** 'Is ambulance covered under the health policy?'

**Bot:**

```text
Yes, ambulance is covered under the health policy. [HEALTH §2.5]

ℹ️ Informational only — based on sample policy wording. This is not advice; the insurer's final policy document prevails.
```
| field | value |
|---|---|
| intent | `answer` (expected `answer`) |
| citations | `['HEALTH-2.5']` (expected first `HEALTH-2.5`) |
| retrieval query | `Is ambulance covered under the health policy?` |
| top hits (clause, hybrid score) | `[('HEALTH-2.5', 0.6904), ('HEALTH-4.1', 0.4504), ('HEALTH-2.4', 0.4235), ('HEALTH-4.5', 0.4094)]` |
| state before → after (active_policy) | `None` → `HEALTH` |
| last_topic after | `Ambulance Cover` |
| generator | `openai_compat`  |
| latency | 451.2 ms |
| result | **PASS** |

## Turn 2
**User:** 'And the limit?'

**Bot:**

```text
The limit for Ambulance Cover is INR 2,000 per hospitalisation. [HEALTH §2.5]

ℹ️ Informational only — based on sample policy wording. This is not advice; the insurer's final policy document prevails.
```
| field | value |
|---|---|
| intent | `answer` (expected `answer`) |
| citations | `['HEALTH-2.5']` (expected first `HEALTH-2.5`) |
| retrieval query | `And the limit for Ambulance Cover?` |
| top hits (clause, hybrid score) | `[('HEALTH-2.5', 0.6734), ('HEALTH-2.2', 0.4656), ('HEALTH-4.5', 0.3873), ('HEALTH-4.1', 0.3703)]` |
| state before → after (active_policy) | `HEALTH` → `HEALTH` |
| last_topic after | `Ambulance Cover` |
| generator | `openai_compat`  |
| latency | 709.9 ms |
| result | **PASS** |
