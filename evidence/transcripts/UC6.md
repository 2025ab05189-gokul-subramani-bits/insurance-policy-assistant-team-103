# UC6 — Elliptical follow-up without a pronoun ('And the limit?')
_Run: 2026-12-10 21:56:01 · backend: extractive · session: d97f9790_  
_Lessons: L1-L3 (context carry-over), L6, L7-L8_

## Turn 1
**User:** 'Is ambulance covered under the health policy?'

**Bot:**

```text
**SecureCare Individual Health Plan — §2.5 Ambulance Cover**
Road ambulance charges are reimbursed up to INR 2,000 per hospitalisation. [HEALTH §2.5]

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
| generator | `extractive`  |
| latency | 12.9 ms |
| result | **PASS** |

## Turn 2
**User:** 'And the limit?'

**Bot:**

```text
**SecureCare Individual Health Plan — §2.5 Ambulance Cover**
Road ambulance charges are reimbursed up to INR 2,000 per hospitalisation. [HEALTH §2.5]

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
| generator | `extractive`  |
| latency | 14.9 ms |
| result | **PASS** |
