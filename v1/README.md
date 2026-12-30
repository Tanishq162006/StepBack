# StepBack

Open [StepBack.html](StepBack.html) in a browser. The demo runs offline, includes the answer key and needs no installation. It is meant for inspection. For a blind evaluation, use the separate prompts in the Python runner.

## Try the first pair

Elmfold earned $180,000 last year. A $4 increase in board costs on 10,000 cartons would reduce operating profit to $140,000 at an unchanged selling price. The contract adjusts the selling price by 75% of the median of three suppliers' cost increases. Compare versions A and B, enter estimates in thousands of dollars, then open the calculation and the archived responses.

| Supplier cost increases | Price rise per carton | Correct operating profit |
|---|---:|---:|
| $4, $0, $0 | $0 | $140,000 |
| $4, $4, $0 | $3 | $170,000 |

The short briefs explicitly give the contract. Strategic decisions by competitors, full report analysis, model training and transfer are future work. The pilot only tests numerical forecast updates.

## What ran

Two local models, Qwen2.5-VL 7B and Llama 3.2 1B, each received 30 independent prompts in shuffled order. Each pair contributed a flawed draft, a flawed draft with a hint and a correct draft without a hint. Every request started a new chat. Models received text and a JSON output schema. They had no tools or answer keys. Each response file records the exact prompt, raw output, model digest, inference settings and Ollama version. Numbers are in thousands of dollars except per-carton changes.

[Direct results](runs/summary.md) count exact forecasts. The Python grader checks for a finite number and nonempty explanation but does not judge the reasoning. A valid change to a correct draft is a false alarm. Invalid answers fail accuracy and are reported separately. Neither model passed a pair. A policy that copies the draft would solve ten individual briefs out of twenty and zero pairs.

[Follow-up results](diagnostics/summary.md) cover 40 additional calls, 20 per model. After seeing Qwen's early results, I asked both models for a particular input and let Python complete the forecast. Qwen got 9 of 10 flawed versions right and 1 of 10 healthy versions right. Llama got 1 and 5 respectively. Correct final amounts can mask implausible answers. For example, a negative principal payment may still produce zero borrowing after the minimum is applied. The input scores expose those errors. Neither the prompt effect nor the calculator effect can be isolated from this comparison.

These cases reuse two templates. The correct borrowing forecasts on healthy cases are always zero. The pilot is vulnerable to shortcuts and arithmetic errors. Ten pairs, one draw per prompt and two small models do not support a model ranking or a claim of generalisation.

## Reproduce locally

From this directory, use Python 3.10 or later. Rebuilding the data, rescoring the archives and compiling the demo use only the standard library.

```sh
python3 stepback.py
python3 evaluate.py
python3 diagnostic.py
python3 -m unittest -v
python3 build_demo.py
```

To run fresh inference with both models already installed and Ollama running on localhost, use new folders. Existing matching requests resume from disk. Model and prompt changes require another folder.

```sh
python3 evaluate.py --model qwen2.5vl:7b --folder repeat-direct
python3 evaluate.py --model llama3.2:1b --folder repeat-direct
python3 evaluate.py --folder repeat-direct
python3 diagnostic.py --model qwen2.5vl:7b --folder repeat-input
python3 diagnostic.py --model llama3.2:1b --folder repeat-input
python3 diagnostic.py --folder repeat-input
```

The default seed is 2027. To explore other input values, import stepback and call `generate(seed=42)`. The function returns companies, briefs and private keys in memory. The archived scores always use the original seed. A fixed seed and zero temperature do not guarantee identical model outputs on other machines.

## Files and assumptions

- [Company accounts](data/companies.json) cover 2024–25. All sales and operating expenses settle in cash. The firms retain earnings. Plant rises with capex and falls with depreciation. Debt stays constant during the historical period. Interest is 5% of debt, tax is 25% of positive pretax income rounded down to whole thousands. No dividends, working capital or deferred tax are modelled.
- [Briefs](data/briefs.json) use only the figures needed for each decision. Sales volume and other expenses stay fixed in the pricing cases. In financing cases, borrowing is the greater of zero and year-end cash requirements less available cash after operations. The historical statements are available for inspection in the demo.
- [Answer key](data/key.json) holds switches, calculations, targets and hints. Each pair changes exactly one token in its brief. The cases are alternative scenarios for the same three fictional firms.
- [Tests](test_stepback.py) verify accounting identities and cash reconciliation, recompute every target, verify prompt separation and paired differences, check invalid answers and controls, exercise 100 additional seeds and check the archived runs.
