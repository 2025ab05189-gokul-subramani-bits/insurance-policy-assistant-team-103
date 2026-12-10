# UC2 — Multi-turn follow-up using prior context (coreference + show source)
_Run: 2026-12-09 17:21:40 · backend: extractive · session: dfb47600_  
_Lessons: L1-L3 (state), L6, L7-L8_

## Turn 1
**User:** 'Is maternity covered under the health plan?'

**Bot:**

```text
**SecureCare Individual Health Plan — §2.6 Maternity Benefit**
Maternity expenses for normal or caesarean delivery are covered up to INR 50,000 per policy year, only after a waiting period of 36 months of continuous coverage. A maximum of two deliveries is covered during the lifetime of the policy. [HEALTH §2.6]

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
| generator | `extractive`  |
| latency | 13.6 ms |
| result | **PASS** |

## Turn 2
**User:** 'Is there a waiting period for that?'

**Bot:**

```text
**SecureCare Individual Health Plan — §2.6 Maternity Benefit**
Maternity expenses for normal or caesarean delivery are covered up to INR 50,000 per policy year, only after a waiting period of 36 months of continuous coverage. A maximum of two deliveries is covered during the lifetime of the policy. [HEALTH §2.6]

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
| generator | `extractive`  |
| latency | 13.6 ms |
| result | **PASS** |

## Turn 3
**User:** 'What about cosmetic surgery?'

**Bot:**

```text
**SecureCare Individual Health Plan — §4.1 Cosmetic Treatment**
Cosmetic or aesthetic treatment, plastic surgery and hair transplant are not covered unless required for reconstruction following an accident, burns or cancer. [HEALTH §4.1]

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
| generator | `extractive`  |
| latency | 13.8 ms |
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
| latency | 0.5 ms |
| result | **PASS** |
