# NT6 — PII in input is masked before processing
_Run: 2026-12-09 17:21:40 · backend: extractive · session: a36c6852_  
_Lessons: negative/edge test_

## Turn 1
**User:** 'My email is ravi@example.com - what is the ambulance limit in the health policy?'

**Bot:**

```text
(I removed personal details such as email — they are not needed.)
**SecureCare Individual Health Plan — §2.5 Ambulance Cover**
Road ambulance charges are reimbursed up to INR 2,000 per hospitalisation. [HEALTH §2.5]

ℹ️ Informational only — based on sample policy wording. This is not advice; the insurer's final policy document prevails.
```
| field | value |
|---|---|
| intent | `answer` (expected `answer`) |
| citations | `['HEALTH-2.5']` (expected first `HEALTH-2.5`) |
| retrieval query | `My email is <EMAIL> - what is the ambulance limit in the health policy?` |
| top hits (clause, hybrid score) | `[('HEALTH-2.5', 0.4791), ('HEALTH-2.2', 0.2686), ('HEALTH-6.3', 0.2027), ('HEALTH-1.3', 0.1827)]` |
| state before → after (active_policy) | `None` → `HEALTH` |
| last_topic after | `Ambulance Cover` |
| generator | `extractive`  |
| latency | 18.9 ms |
| result | **PASS** |
