# StepBack results

Counts use one call per version per prompt. Both means the two forecasts in a pair are correct. False alarms count valid changes to a correct draft. Invalid answers fail separately. Formula and Python rows reuse the same calls.

| Model | Cases | Method | Pairs | Fixed | Kept | Both | False alarms | Invalid outputs |
|---|---|---|---:|---:|---:|---:|---:|---:|
| qwen2.5vl:7b | revised | Direct | 12 | 0 | 2 | 0 | 10 | 0 |
| qwen2.5vl:7b | pricing | Direct | 6 | 0 | 2 | 0 | 4 | 0 |
| qwen2.5vl:7b | liquidity | Direct | 6 | 0 | 0 | 0 | 6 | 0 |
| qwen2.5vl:7b | report | Direct | 1 | 0 | 0 | 0 | 1 | 0 |
| qwen2.5vl:7b | revised | Formula prompt | 12 | 0 | 1 | 0 | 11 | 0 |
| qwen2.5vl:7b | revised | Python | 12 | 0 | 0 | 0 | 12 | 0 |
| qwen2.5vl:7b | pricing | Formula prompt | 6 | 0 | 1 | 0 | 5 | 0 |
| qwen2.5vl:7b | pricing | Python | 6 | 0 | 0 | 0 | 6 | 0 |
| qwen2.5vl:7b | liquidity | Formula prompt | 6 | 0 | 0 | 0 | 6 | 0 |
| qwen2.5vl:7b | liquidity | Python | 6 | 0 | 0 | 0 | 6 | 0 |
| qwen2.5vl:7b | report | Formula prompt | 1 | 0 | 0 | 0 | 1 | 0 |
| qwen2.5vl:7b | report | Python | 1 | 0 | 0 | 0 | 1 | 0 |
| qwen3.5:9b | revised | Direct | 12 | 0 | 0 | 0 | 12 | 0 |
| qwen3.5:9b | pricing | Direct | 6 | 0 | 0 | 0 | 6 | 0 |
| qwen3.5:9b | liquidity | Direct | 6 | 0 | 0 | 0 | 6 | 0 |
| qwen3.5:9b | report | Direct | 1 | 0 | 0 | 0 | 1 | 0 |
| qwen3.5:9b | revised | Formula prompt | 12 | 0 | 0 | 0 | 12 | 0 |
| qwen3.5:9b | revised | Python | 12 | 1 | 0 | 0 | 6 | 11 |
| qwen3.5:9b | pricing | Formula prompt | 6 | 0 | 0 | 0 | 6 | 0 |
| qwen3.5:9b | pricing | Python | 6 | 1 | 0 | 0 | 5 | 1 |
| qwen3.5:9b | liquidity | Formula prompt | 6 | 0 | 0 | 0 | 6 | 0 |
| qwen3.5:9b | liquidity | Python | 6 | 0 | 0 | 0 | 1 | 10 |
| qwen3.5:9b | report | Formula prompt | 1 | 0 | 0 | 0 | 1 | 0 |
| qwen3.5:9b | report | Python | 1 | 0 | 0 | 0 | 1 | 0 |
| qwen3.5:9b | original | Direct | 10 | 0 | 2 | 0 | 8 | 1 |
