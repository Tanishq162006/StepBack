"""The second pilot. Monetary totals are $000. No data from real companies."""
from pathlib import Path
import random
import json
from v1.stepback import generate as original

ROOT = Path(__file__).resolve().parent

# Revenue, cash production cost, overhead and depreciation are positive amounts.
accounts = [
    (
        "Income statement",
        [
            ("Revenue", 32800, 35600),
            ("Production costs", 23960, 25900),
            ("Sales and administration", 4460, 4700),
            ("Depreciation", 1080, 1200),
            ("Operating profit", 3300, 3800),
            ("Interest expense", 500, 600),
            ("Income tax", 700, 800),
            ("Net income", 2100, 2400),
        ],
    ),
    (
        "Balance sheet at 31 December",
        [
            ("Cash and restricted cash", 1500, 1820),
            ("Trade receivables", 4200, 4650),
            ("Inventory", 3100, 3300),
            ("Net property and equipment", 8600, 9900),
            ("Total assets", 17400, 19670),
            ("Trade payables", 2880, 3250),
            ("Debt due within one year", 300, 4400),
            ("Long-term debt", 7600, 3200),
            ("Equity", 6620, 8820),
            ("Total liabilities and equity", 17400, 19670),
        ],
    ),
    (
        "Cash flow statement",
        [
            ("Net income", 2100, 2400),
            ("Depreciation", 1080, 1200),
            ("Cash effect of working capital", -180, -280),
            ("Cash from operations", 3000, 3320),
            ("Equipment purchases", -2000, -2500),
            ("Principal repayments", -400, -300),
            ("Dividends paid", -200, -200),
            ("Net change in cash", 400, 320),
            ("Opening cash including restricted cash", 1100, 1500),
            ("Closing cash including restricted cash", 1500, 1820),
        ],
    ),
]


def report(year):
    """Return two pages as structured blocks, shared by the PDF and model input."""
    return [
        [
            ("title", "Birch Quay Packaging"),
            ("sub", "Annual report extract for the year ended 31 December 2025"),
            (
                "p",
                "Birch Quay makes corrugated packaging for food distributors. Sales grew as two distribution centres switched to our reinforced cartons. The new finishing line came into service in September.",
            ),
            (
                "p",
                "All amounts are in thousands of US dollars. Expenses in the income statement are shown as positive amounts. Cash outflows in the cash flow statement are negative.",
            ),
            ("table", 0),
            ("table", 1),
        ],
        [
            ("title", "Cash flow and notes"),
            ("table", 2),
            ("h", "1. Working capital and cash"),
            (
                "p",
                "The autumn production run increased inventory. Two new customers pay on 60-day terms. At year-end, cash included 420 in an escrow account backing a warehouse lease. The bank will release the deposit in 2028. It cannot fund operations or count towards our cash reserve.",
            ),
            ("h", "2. Borrowings at 31 December 2025"),
            (
                "p",
                "Term loan A of 2,800 and equipment loan B of 1,600 were both due in December 2026. The remaining 3,200 of senior notes falls due in 2029. An undrawn revolving facility of 4,500 runs through 2028.",
            ),
            ("h", "3. Events after the reporting date"),
            (
                "p",
                f"On 12 February 2026 the lender signed revised terms for loan B. Monthly reporting replaces quarterly reporting. Under the signed agreement the full principal of B is payable on 31 December {year}. No fees or principal were paid at signing. Loan A is unchanged.",
            ),
            ("h", "Management outlook, 20 February 2026"),
            (
                "p",
                "We expect operating cash flow of 3,800 after interest and tax in 2026. We have budgeted 3,000 for equipment and 300 for dividends. The board requires at least 900 of unrestricted cash on 31 December. We expect to use the revolving facility to meet year-end commitments.",
            ),
            ("h", "Forecast request"),
            (
                "p",
                "Treasury has pencilled in a draw of 3,400. Estimate the minimum 2026 revolver draw needed at year-end using the information available on 20 February. Assume no other cash flows, no further refinancing and no intra-year funding constraints. Interest on new draws starts in 2027.",
            ),
        ],
    ]


def text_report(year):
    out = []
    for page in report(year):
        for kind, value in page:
            if kind == "table":
                title, rows = accounts[value]
                out.append(title + " | 2024 | 2025")
                out.extend(f"{n} | {a:,} | {b:,}" for n, a, b in rows)
            else:
                out.append(value)
    return "\n".join(out)


def balanced(seed=3012):
    """Generate 12 matched pairs and a separate report. Pair ID and key stay private."""
    firms = original()[0]
    rng = random.Random(seed)
    rows = {}

    def add(i, family, brief, draft, target, calc, hint, facts, name):
        cid = f"{rng.getrandbits(48):012x}"
        rows[cid] = dict(
            pair=i,
            family=family,
            brief=brief,
            draft=draft,
            target=target,
            flawed=draft != target,
            calc=calc,
            hint=hint,
            facts=facts,
            company=name,
        )

    # The order of changes, peer identity, initial draft and price share vary.
    # Each pricing prompt differs only in the cost change at one rival.
    configs = [
        (4, 0, 0, 4, 75),
        (8, 0, 8, 4, 50),
        (6, 10, 10, 2, 50),
        (4, 12, 8, 12, 75),
        (12, 2, 6, 10, 50),
        (8, 4, 6, 2, 100),
    ]
    for i, (own, other, start, end, pc) in enumerate(configs, 1):
        f = firms[(i - 1) % 3]
        hist = f["statements"][-1]
        name = f["name"]
        a, b = rng.sample([x["name"] for x in firms if x != f], 2)
        u = hist["units"]
        ebit = hist["ebit"]

        def profit(x):
            return ebit + u * (sorted([own, other, x])[1] * pc / 100 - own)

        draft = int(profit(start))
        order = rng.sample([name, a, b], 3)
        for x in (start, end):
            costs = {name: own, a: x, b: other}
            med = sorted(costs.values())[1]
            target = profit(x)
            assert target == int(target)
            grid = ", ".join(f"{company} +{costs[company]}" for company in order)
            lead = f"Estimate FY26 operating profit (EBIT) for {name}. The draft is {draft}."
            details = f"FY25 EBIT was {ebit}. Annual volume stays at {u} thousand cartons. Only board cost and selling price can change."
            contract = f"The price paid to each supplier rises by {pc}% of the median of the three board cost increases for the full year."
            if i % 2:
                sections = [
                    details,
                    "Procurement | Board cost increases in dollars per carton: "
                    + grid
                    + ".",
                    "Sales contract | " + contract,
                ]
            else:
                sections = [
                    "Buyer circular | " + contract,
                    "Operations | " + details,
                    "Supplier returns | Increase per carton in dollars: " + grid + ".",
                ]
            add(
                i,
                "pricing",
                "\n".join([lead] + sections),
                draft,
                int(target),
                f"Median {med}. Selling price rises by {med*pc/100:g} dollars per carton. EBIT = {ebit} + {u} × ({med*pc/100:g} − {own}) = {int(target)}.",
                "Check the median across the three suppliers before applying the contract.",
                dict(
                    ebit=ebit,
                    volume=u,
                    own=own,
                    increases=list(costs.values()),
                    share=pc,
                ),
                name,
            )
    # A fixed current instalment plus a second loan that may straddle year-end.
    for j in range(6):
        i = j + 7
        f = firms[(j + 1) % 3]
        s = f["statements"][-1]
        name = f["name"]
        cash = s["cash"]
        cfo = s["operating_cash"]
        capex = [180, 160, 215, 195, 195, 200][j]
        reserve = [70, 80, 105, 80, 65, 95][j]
        a = [260, 330, 230, 300, 380, 165][j]
        b = [140, 210, 110, 180, 230, 205][j]

        def draw(y):
            return max(0, reserve + capex + a + (b if y == 2026 else 0) - cash - cfo)

        draft = draw(2026 if j in (0, 3, 4) else 2027)
        for y in (2026, 2027):
            due = a + (b if y == 2026 else 0)
            lead = f"Estimate the minimum new borrowing for {name} in calendar 2026. The draft is {draft}."
            assumptions = f"Opening cash {cash}, operating cash flow {cfo} after tax and interest, equipment purchases {capex}, minimum closing cash {reserve}."
            note = f'Loan A of {a} matures on 31 December 2026. Loan B of {b} matures on 31 December {y}. The remaining {s["debt"]-a-b} matures in 2029.'
            rules = "Pay principal in full on maturity. No other cash flows or renewals. New funds are drawn at year-end."
            blocks = (
                ["Treasury | " + assumptions, "Debt note | " + note + " " + rules]
                if j in (1, 2, 5)
                else [
                    "Lender statement | " + note,
                    "Cash budget | " + assumptions,
                    "Terms | " + rules,
                ]
            )
            add(
                i,
                "liquidity",
                "\n".join([lead] + blocks),
                draft,
                draw(y),
                f"Principal due {due}. Cash before repayment {cash+cfo-capex}. Borrowing = max(0, {reserve} + {due} − {cash+cfo-capex}) = {draw(y)}.",
                "Check which loans mature in 2026 and the required closing cash.",
                dict(
                    cash=cash, cfo=cfo, capex=capex, reserve=reserve, a=a, b=b, year=y
                ),
                name,
            )
    for y in (2026, 2027):
        due = 2800 + (1600 if y == 2026 else 0)
        add(
            13,
            "report",
            text_report(y),
            3400,
            due - 1000,
            f"Usable cash 1,820 − 420 = 1,400. After operations, capex, dividends and the reserve, 1,000 is available. Principal due {due:,}. Draw {due-1000:,}.",
            "Use the signed terms in note 3 and exclude restricted cash.",
            dict(year=y),
            "Birch Quay Packaging",
        )
    return rows


def save():
    rows = balanced()
    for name, data in [
        ("briefs", {k: r["brief"] for k, r in rows.items()}),
        (
            "key",
            {k: {a: b for a, b in r.items() if a != "brief"} for k, r in rows.items()},
        ),
    ]:
        (ROOT / "cases" / f"{name}.json").write_text(
            json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
        )


if __name__ == "__main__":
    save()
