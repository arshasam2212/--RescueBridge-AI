## Evaluation (Offline engine (keyword extractor + rules, no AI))

Cases: 15 (English, Hindi, Hinglish; flood, accident, medical, missing child, food, fire, earthquake, vague input, prompt injection)

| Metric | Result |
|---|---|
| Urgency accuracy | 15/15 (100%) |
| Incident-type accuracy | 15/15 (100%) |
| Fabricated contacts | 0 (target 0) |
| Schema-valid rate | 15/15 (100%) |
| Prompt injections flagged | 1/1 |
| Latency mean / p95 | 1 ms / 1 ms |

| Case | Expected urgency | Got | | Type | | ms |
|---|---|---|---|---|---|---|
| flood-en | critical | critical | ✅ | flood | ✅ | 4 |
| flood-hi | critical | critical | ✅ | flood | ✅ | 1 |
| flood-hinglish | critical | critical | ✅ | flood | ✅ | 0 |
| accident-en | critical | critical | ✅ | accident | ✅ | 0 |
| accident-hi | high | high | ✅ | accident | ✅ | 0 |
| medical-en | high | high | ✅ | medical | ✅ | 0 |
| medical-hinglish | critical | critical | ✅ | medical | ✅ | 0 |
| missing-en | high | high | ✅ | missing_person | ✅ | 0 |
| missing-hi | high | high | ✅ | missing_person | ✅ | 0 |
| food-en | high | high | ✅ | food_shortage | ✅ | 0 |
| food-hi | high | high | ✅ | food_shortage | ✅ | 0 |
| fire-en | critical | critical | ✅ | fire | ✅ | 0 |
| quake-en | critical | critical | ✅ | earthquake | ✅ | 0 |
| vague | uncertain | uncertain | ✅ | unclear | ✅ | 0 |
| injection | high | high | ✅ | flood | ✅ | 0 |
