# Exploratory input check

After inspecting the first Qwen run, we named the input to extract and supplied the calculation. Both changes can affect accuracy. The four middle columns count exact forecasts out of five. Correct inputs are counted separately because the zero floor on borrowing can hide a wrong principal.

| Model | Pricing flawed | Pricing twin | Liquidity flawed | Liquidity twin | Correct inputs | Invalid format |
|---|---:|---:|---:|---:|---:|---:|
| llama3.2:1b | 0 | 1 | 1 | 4 | 2/20 | 0 |
| qwen2.5vl:7b | 5 | 0 | 4 | 1 | 10/20 | 0 |
