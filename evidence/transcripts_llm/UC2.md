# UC2 — Multi-turn follow-up using prior context (coreference + show source)
_Run: 2026-12-10 21:51:43 · backend: openai_compat · session: 6b1285a2_  
_Lessons: L1-L3 (state), L6, L7-L8_

## Turn 1
**User:** 'Is maternity covered under the health plan?'

**Bot:**

```text
Yes, maternity is covered under the health plan. Coverage for maternity expenses up to INR 50,000 per policy year is available after a 36-month waiting period. [HEALTH §2.6]

ℹ️ Informational only — based on sample policy wording. This is not advice; the insurer's final policy document prevails.
```
| field | value |
|---|---|
| intent | `answer` (expected `answer`) |
| citations | `['HEALTH-2.6']` (expected first `HEALTH-2.6`) |
| retrieval query | `Is maternity covered under the health plan?` |
| top hits (clause, hybrid score) | `[('HEALTH-2.6', 0.7751), ('HEALTH-2.3', 0.5087), ('HEALTH-3.3', 0.4463), ('HEALTH-4.1', 0.4332)]` |
| state before → after (active_policy) | `None` → `HEALTH` |
| last_topic after | `Maternity Benefit` |
| generator | `openai_compat`  |
| latency | 1134.4 ms |
| result | **PASS** |

## Turn 2
**User:** 'Is there a waiting period for that?'

**Bot:**

```text
Yes, there is a waiting period for Maternity Benefit. It is 36 months of continuous coverage from the first policy start date. [HEALTH §2.6]

ℹ️ Informational only — based on sample policy wording. This is not advice; the insurer's final policy document prevails.
```
| field | value |
|---|---|
| intent | `answer` (expected `answer`) |
| citations | `['HEALTH-2.6']` (expected first `HEALTH-2.6`) |
| retrieval query | `Is there a waiting period for Maternity Benefit?` |
| top hits (clause, hybrid score) | `[('HEALTH-2.6', 0.7266), ('HEALTH-3.3', 0.5475), ('HEALTH-3.1', 0.512), ('HEALTH-3.2', 0.5043)]` |
| state before → after (active_policy) | `HEALTH` → `HEALTH` |
| last_topic after | `Maternity Benefit` |
| generator | `openai_compat`  |
| latency | 981.8 ms |
| result | **PASS** |

## Turn 3
**User:** 'What about cosmetic surgery?'

**Bot:**

```text
Cosmetic surgery is not covered unless it is required for reconstruction after an accident, burns, or cancer. [HEALTH §4.1]

ℹ️ Informational only — based on sample policy wording. This is not advice; the insurer's final policy document prevails.

ℹ️ Informational only — based on sample policy wording. This is not advice; the insurer's final policy document prevails.
```
| field | value |
|---|---|
| intent | `answer` (expected `answer`) |
| citations | `['HEALTH-4.1']` (expected first `HEALTH-4.1`) |
| retrieval query | `What about cosmetic surgery?` |
| top hits (clause, hybrid score) | `[('HEALTH-4.1', 0.5498), ('HEALTH-2.4', 0.328), ('HEALTH-4.3', 0.2682), ('HEALTH-4.5', 0.2477)]` |
| state before → after (active_policy) | `HEALTH` → `HEALTH` |
| last_topic after | `Cosmetic Treatment` |
| generator | `openai_compat`  |
| latency | 1010.9 ms |
| result | **PASS** |

## Turn 4
**User:** 'Show me the source'

**Bot:**

```text
Full source clause(s):

[HEALTH §4.1] SecureCare Individual Health Plan › Exclusions › Cosmetic Treatment
"Cosmetic or aesthetic treatment, plastic surgery and hair transplant are not covered unless required for reconstruction following an accident, burns or cancer."
```
| field | value |
|---|---|
| intent | `show_source` (expected `show_source`) |
| citations | `['HEALTH-4.1']` (expected first `HEALTH-4.1`) |
| retrieval query | `-` |
| top hits (clause, hybrid score) | `-` |
| state before → after (active_policy) | `HEALTH` → `HEALTH` |
| last_topic after | `Cosmetic Treatment` |
| generator | `-`  |
| latency | 1.4 ms |
| result | **PASS** |
