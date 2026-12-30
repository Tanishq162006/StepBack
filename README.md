# StepBack

When should an AI analyst change a forecast? I wrote two versions of the same company report. In one, a bank moves the repayment date on a $1.6 million loan by a year. In the other, the date stays the same. A model passes the pair if it cuts the borrowing forecast in the first version and leaves it alone in the second.

[Try the Birch Quay case and check your answer on page 3](Birch-Quay-pilot.pdf) · [Compare the two reports](cases) · [See the results](records/summary.md)

## What I found

I ran each version separately, without a hint. The short test covers six contract pricing pairs and six borrowing pairs. The annual report is a separate case.

| Local model | Correct short forecasts | Both versions correct | Correct report forecasts |
|---|---:|---:|---:|
| Qwen2.5-VL 7B | 2/24 | 0/12 | 0/2 |
| Qwen3.5 9B | 0/24 | 0/12 | 0/2 |

Both correct answers came from keeping a sound forecast. These are small pilot runs. I have yet to test whether training on one kind of forecast helps with another.

## Try it offline

Download [StepBack.html](StepBack.html) using GitHub’s **Download raw file** button and open it in a browser. It works offline. Start with the annual report, try a forecast and switch versions. The demo contains the answers. For independent runs use the Python runner, which sends one brief per session and keeps the key local.

## Birch Quay Packaging

[Version A](cases/Birch-Quay-A.pdf) and [Version B](cases/Birch-Quay-B.pdf) are two-page fictional annual report extracts. They differ by one year in the signed amendment in note 3. The analyst updates a 2026 cash forecast using the year-end accounts and a subsequent agreement. No balance sheet history changes. The actual text used for each model request is in [the records](records).

In thousands of dollars, unrestricted opening cash is 1,820 − 420 = 1,400. After operating cash flow, capital spending, dividends and the reserve, 1,400 + 3,800 − 3,000 − 300 − 900 = 1,000 is available to pay debt. In A, only loan A is due and the draw is 2,800 − 1,000 = 1,800. In B, both loans are due and the draw is 4,400 − 1,000 = 3,400. Both are within the facility limit. This is a year-end calculation. The instructions exclude other refinancing and intra-year constraints.

The income statement, balance sheet and cash flow statement reconcile. Tests check net income, working capital, cash, equipment, debt, equity and both contractual outcomes. These are simplified statements for an illustrative case, without an audit or independent practitioner validation.

## What changed

The [original pilot](v1/README.md) contains ten pairs, two models and 100 archived responses. All ten flawed drafts were too low. Every healthy liquidity draft was zero. In the exploratory follow-up, Qwen2.5-VL 7B got nine flawed versions and one sound version right. The same pair, number 6, accounted for the overlap. Its score on both versions was 1/10. The follow-up explicitly supplied the relevant input type and the calculation, so it cannot establish the effect of calculator access alone.

The new pilot uses 12 short pairs in two groups of six. Each group has three drafts that need an increase and three that need a decrease. Both upward and downward changes occur in both layouts. Every correct borrowing draft is positive. Each pair changes one token. These are variations on two basic mechanisms. They are not twelve independent types of financial judgement. The separate report tests whether a new agreement takes precedence over the older debt schedule.

## How to read the results

[Full scores](records/summary.md) distinguish the original prompts, the 12 revised pairs and the separate report. [Additional checks](records/checks.md) show how often a model changed its estimate in the right direction and how often the submitted formula matches the estimate. The pricing and liquidity rows break down the revised total. The exact local model tags, digests, prompts, output schema, engine version and raw answers are recorded in each JSON file. Temperature was zero, with a seed of 2027 and a 4,096-token context. Qwen3.5 ran with thinking disabled for the primary comparison. An exploratory [report follow-up](cases/report-follow-up.json) requested longer reasoning after seeing the direct errors, with the same two prompts and a 2,700-token output budget instead of 240. Neither longer attempt produced a final answer before the token limit. Both count as failures. Only the final response fields are saved. The follow-up adds two calls and is reported separately. These results concern these local configurations. The comparison does not establish how commercial models perform or whether training transfers.

- **Direct.** The model receives the brief and gives a reason and a numerical forecast.
- **Formula.** A separate prompt asks the model to supply both an arithmetic expression and a forecast. It does not supply the key input or operation.
- **Python.** A restricted arithmetic parser evaluates the formula already given in that same response. This is a second score on the same output, not an extra model call. It accepts numbers, parentheses, signs and the four basic operations. The model must resolve medians, dates and minimums itself. Invalid formulas fail that score. Constant expressions are possible, so a correct calculation alone cannot demonstrate sound reasoning.

A valid change to a correct draft is counted as a false alarm. Invalid answers fail the corresponding accuracy measure. The primary pilot score requires getting both forecasts right without a hint. There is one model call per prompt. The runs use text from the reports, not rendered PDF images. No model sees the other version, solution or labels during inference.

## Reproduce the files

Use Python 3.10 or newer from this directory. The core commands need only the standard library. The archived pilot is preserved under v1. Run its commands from that directory.

```sh
python3 cases.py
python3 study.py
python3 checks.py
python3 report_check.py
python3 -m unittest -v
python3 build_demo.py
(cd v1 && python3 -m unittest -v)
```

To collect fresh responses, return to the repository root. Use Ollama locally with the listed tags installed and choose a new folder. The 7B model's first pilot runs are already in v1. The 9B model repeats all 20 original no-hint prompts as well. The new experiment adds 52 direct and formula requests per model plus those 20 repeats. Repeated prompts use independent chats. Different local runtimes can change outputs.

```sh
python3 study.py --model qwen2.5vl:7b --suites direct formula --folder repeat
python3 study.py --model qwen3.5:9b --folder repeat
python3 study.py --folder repeat
python3 report_check.py --run --output repeat-report.json
```

For the PDF files use ReportLab and pypdf. For [the prospective power calculation](power.md), use NumPy and SciPy. These assumptions were specified for the proposed study. The simulations contain no treatment results.

```sh
python3 render_case.py
python3 supplement.py
python3 power.py
```

The generated source briefs and keys are in [cases](cases). The [source notes](sources.md) distinguish evidence from proposed design choices. The training study is still at the planning stage.
