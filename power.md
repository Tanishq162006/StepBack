# Planning the transfer test

These numbers come from assumptions, not the model runs. Each row uses 20,000 simulated studies. Both tests must pass. We compare the original model to one prespecified training seed. Two further seeds are replications, never extra independent cases.

| Pairs | Within-scenario correlation | True gain | True extra false alarms | Gain detected | Alarm margin met | Both met |
|---:|---:|---:|---:|---:|---:|---:|
| 80 | 0.05 | 12 pp | 0 pp | 55.3% | 30.6% | 20.6% |
| 400 | 0.05 | 12 pp | 0 pp | 97.7% | 73.2% | 72.0% |
| 800 | 0.05 | 12 pp | 0 pp | 99.7% | 87.3% | 87.2% |
| 800 | 0.15 | 12 pp | 0 pp | 92.8% | 62.6% | 59.9% |
| 800 | 0.05 | 6 pp | 0 pp | 65.0% | 87.2% | 58.6% |
| 800 | 0.05 | 12 pp | 2 pp | 99.7% | 48.1% | 48.0% |
| 800 | 0.05 | 0 pp | 0 pp | 2.4% | 87.2% | 2.3% |
| 800 | 0.05 | 12 pp | 5 pp | 99.8% | 3.5% | 3.5% |

## Assumptions

Forty independently authored scenarios, twenty per unseen problem type, each with 2, 10 or 20 paired variants. A scenario is a distinct economic setup. Rewordings, changes of numbers and repeated calls remain in the same cluster. The two problem types have equal weight. These simulations cannot support a claim about other problem types.

At the central effect, 19% of pairs switch from fail to pass and 7% switch from pass to fail. Five percent of sound forecasts acquire a false alarm and 5% lose one. In 4% of pairs both indicators change, in opposite directions. Within a scenario the event probabilities are drawn from a Dirichlet distribution. Conditional multinomial draws then give the outcomes. More dependence means less information from new variants. These are planning choices, not estimated rates.

The change in each outcome is averaged within scenario first. The standard error is the square root of the average within-family sample variance of these means divided by 40. We use two-sided 95% t intervals with 38 degrees of freedom. Zero estimated variance is flagged as inconclusive. The lower bound on paired accuracy must exceed zero and the upper bound on extra false alarms must be below 5 percentage points. The latter is a proposed tolerance of fewer than one additional unnecessary revision per 20 correct drafts. It is a design choice for discussion with practitioners, not an industry standard.

If the March practice study suggests high dependence, add distinct scenarios within budget or report the result as imprecise. Keep the decision thresholds fixed. The simulation uses seed 1706. Monte Carlo standard error is at most 0.36 percentage points per reported rate.
