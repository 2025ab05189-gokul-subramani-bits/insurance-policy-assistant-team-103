# UC4 — Policy inferred from retrieval, then explicit policy switch
_Run: 2026-12-09 17:21:40 · backend: extractive · session: 39e48097_  
_Lessons: L1-L3, L6, L7-L8_

## Turn 1
**User:** 'My car was stolen. How soon must I inform the insurer and police?'

**Bot:**

```text
**DriveSafe Private Car Package Policy — §4.1 Intimation**
The insurer must be informed of any accident or loss immediately and in any case within 48 hours. In case of theft, a First Information Report (FIR) must be filed with the police within 24 hours. [MOTOR §4.1]

ℹ️ Informational only — based on sample policy wording. This is not advice; the insurer's final policy document prevails.
```
| field | value |
|---|---|
| intent | `answer` (expected `answer`) |
| citations | `['MOTOR-4.1']` (expected first `MOTOR-4.1`) |
| retrieval query | `My car was stolen. How soon must I inform the insurer and police?` |
| top hits (clause, hybrid score) | `[('MOTOR-4.1', 0.6857), ('MOTOR-1.1', 0.3793), ('MOTOR-4.3', 0.3731), ('MOTOR-4.4', 0.3658)]` |
| state before → after (active_policy) | `None` → `MOTOR` |
| last_topic after | `Intimation` |
| generator | `extractive`  |
| latency | 13.3 ms |
| result | **PASS** |

## Turn 2
**User:** 'For the travel policy, within how many days must I submit a claim?'

**Bot:**

```text
**GlobeGuard International Travel Policy — §4.2 Claim Submission**
Claims must be submitted within 30 days of return to India with the claim form, passport copy with travel stamps, boarding passes, medical reports, original bills and, for baggage claims, the Property Irregularity Report from the airline. [TRAVEL §4.2]

ℹ️ Informational only — based on sample policy wording. This is not advice; the insurer's final policy document prevails.
```
| field | value |
|---|---|
| intent | `answer` (expected `answer`) |
| citations | `['TRAVEL-4.2']` (expected first `TRAVEL-4.2`) |
| retrieval query | `For the travel policy, within how many days must I submit a claim?` |
| top hits (clause, hybrid score) | `[('TRAVEL-4.2', 0.6214), ('TRAVEL-4.1', 0.3485), ('TRAVEL-5.1', 0.303), ('TRAVEL-4.3', 0.2543)]` |
| state before → after (active_policy) | `MOTOR` → `TRAVEL` |
| last_topic after | `Claim Submission` |
| generator | `extractive`  |
| latency | 12.8 ms |
| result | **PASS** |
