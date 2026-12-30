"""Prospective sensitivity calculation. Uses numpy and scipy, no pilot outputs."""
from pathlib import Path
import numpy as np
from scipy.stats import t

TRIALS = 20000
SEED = 1706
# Changes are (post-training minus pre-training) for pass and false alarm.
# Passing both drafts precludes a false alarm. We model compatible changes only.
CHANGE = np.array([[1, 0], [-1, 0], [1, -1], [-1, 1], [0, 1], [0, -1], [0, 0]])


def simulate(n, rho, gain=0.12, alarm=0.0, clusters=40):
    # 26% switch paired success, 10% switch false alarm, 4% switch both.
    prob = np.array(
        [
            0.11 + gain / 2,
            0.11 - gain / 2,
            0.02,
            0.02,
            0.03 + alarm / 2,
            0.03 - alarm / 2,
            0.68,
        ]
    )
    assert np.allclose(prob @ CHANGE, [gain, alarm]) and np.isclose(prob.sum(), 1)
    rng = np.random.default_rng(SEED)
    crit = t.ppf(0.975, clusters - 2)
    hits = np.zeros(3)
    for _ in range(TRIALS // 500):
        if rho:
            probs = rng.dirichlet(prob * (1 / rho - 1), size=(500, clusters))
            counts = rng.multinomial(n, probs)
        else:
            counts = rng.multinomial(n, prob, size=(500, clusters))
        # Two equally weighted held-out families. Keep every variant of a
        # scenario together, and estimate uncertainty between scenarios.
        d = (counts @ CHANGE / n).reshape(500, 2, clusters // 2, 2)
        avg = d.mean(axis=(1, 2))
        se = (d.var(axis=2, ddof=1).mean(axis=1) / clusters) ** 0.5
        gain_ok = (avg[:, 0] - crit * se[:, 0] > 0) & (se[:, 0] > 0)
        harm_ok = (avg[:, 1] + crit * se[:, 1] < 0.05) & (se[:, 1] > 0)
        hits += np.array([gain_ok.sum(), harm_ok.sum(), (gain_ok & harm_ok).sum()])
    return hits / TRIALS


def report():
    lines = [
        "# Planning the transfer test",
        "",
        "These numbers come from assumptions, not the model runs. Each row uses 20,000 simulated studies. Both tests must pass. We compare the original model to one prespecified training seed. Two further seeds are replications, never extra independent cases.",
        "",
        "| Pairs | Within-scenario correlation | True gain | True extra false alarms | Gain detected | Alarm margin met | Both met |",
        "|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for n, r, g, a in [
        (2, 0.05, 0.12, 0),
        (10, 0.05, 0.12, 0),
        (20, 0.05, 0.12, 0),
        (20, 0.15, 0.12, 0),
        (20, 0.05, 0.06, 0),
        (20, 0.05, 0.12, 0.02),
        (20, 0.05, 0, 0),
        (20, 0.05, 0.12, 0.05),
    ]:
        rates = simulate(n, r, g, a)
        vals = [str(n * 40), str(r), f"{g*100:g} pp", f"{a*100:g} pp"] + [
            f"{x:.1%}" for x in rates
        ]
        lines.append("| " + " | ".join(vals) + " |")
    lines.extend(
        [
            "",
            "## Assumptions",
            "",
            "Forty independently authored scenarios, twenty per unseen problem type, each with 2, 10 or 20 paired variants. A scenario is a distinct economic setup. Rewordings, changes of numbers and repeated calls remain in the same cluster. The two problem types have equal weight. These simulations cannot support a claim about other problem types.",
            "",
            "At the central effect, 19% of pairs switch from fail to pass and 7% switch from pass to fail. Five percent of sound forecasts acquire a false alarm and 5% lose one. In 4% of pairs both indicators change, in opposite directions. Within a scenario the event probabilities are drawn from a Dirichlet distribution. Conditional multinomial draws then give the outcomes. More dependence means less information from new variants. These are planning choices, not estimated rates.",
            "",
            "The change in each outcome is averaged within scenario first. The standard error is the square root of the average within-family sample variance of these means divided by 40. We use two-sided 95% t intervals with 38 degrees of freedom. Zero estimated variance is flagged as inconclusive. The lower bound on paired accuracy must exceed zero and the upper bound on extra false alarms must be below 5 percentage points. The latter is a proposed tolerance of fewer than one additional unnecessary revision per 20 correct drafts. It is a design choice for discussion with practitioners, not an industry standard.",
            "",
            "If the March practice study suggests high dependence, add distinct scenarios within budget or report the result as imprecise. Keep the decision thresholds fixed. The simulation uses seed 1706. Monte Carlo standard error is at most 0.36 percentage points per reported rate.",
            "",
        ]
    )
    return "\n".join(lines)


if __name__ == "__main__":
    result = report()
    print(result)
    Path(__file__).with_name("power.md").write_text(result)
