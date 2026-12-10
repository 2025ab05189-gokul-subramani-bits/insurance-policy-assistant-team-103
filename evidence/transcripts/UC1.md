# UC1 — Single-turn coverage lookup with citation
_Run: 2026-12-09 17:21:35 · backend: extractive · session: 17b83ffb_  
_Lessons: L1-L3, L6, L7-L8_

## Turn 1
**User:** 'Does the health policy cover maternity expenses?'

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
| retrieval query | `Does the health policy cover maternity expenses?` |
| top hits (clause, hybrid score) | `[('HEALTH-2.6', 0.7763), ('HEALTH-2.3', 0.5657), ('HEALTH-3.3', 0.4496), ('HEALTH-2.5', 0.393)]` |
| state before → after (active_policy) | `None` → `HEALTH` |
| last_topic after | `Maternity Benefit` |
| generator | `extractive`  |
| latency | 5329.5 ms |
| result | **PASS** |
