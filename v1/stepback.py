"""Generate fictional carton makers and their FY26 forecast briefs. Money in $000."""
from pathlib import Path
import json
import random
import math
import re

NAMES = ("Elmfold", "Pinewell", "Reedbox")
ROOT = Path(__file__).resolve().parent
DEFAULT_SEED = 2027


def company(name, units, price, cost, debt, cash, annual_capex):
    # Thousands of cartons, dollars per carton. Cash sales and costs.
    rows = []
    plant, equity = 600, 600 + cash - debt
    for year, volume in [(2024, units-1), (2025, units)]:
        sales = price * volume
        expenses = cost * volume + 120
        dep, interest = 40, debt // 20
        ebit = sales - expenses - dep
        tax = max(0, (ebit - interest) // 4)
        income = ebit - interest - tax
        cfo = income + dep
        start = cash
        cash += cfo - annual_capex
        plant += annual_capex - dep
        equity += income
        rows.append(dict(year=year, units=volume, sales=sales, expenses=expenses,
                         depreciation=dep, ebit=ebit, interest=interest, tax=tax,
                         net_income=income, operating_cash=cfo, investing_cash=-annual_capex,
                         financing_cash=0, opening_cash=start, cash=cash, plant=plant,
                         assets=cash+plant, debt=debt, equity=equity))
    return dict(name=name, price=price, cost=cost, statements=rows)


def check(company_record):
    prev = None
    for s in company_record["statements"]:
        assert s['assets'] == s['cash'] + s['plant'] == s['debt'] + s['equity']
        assert s['ebit'] == s['sales'] - s['expenses'] - s['depreciation']
        assert s['net_income'] == s['ebit'] - s['interest'] - s['tax']
        assert s['operating_cash'] == s['net_income'] + s['depreciation']
        assert s['cash'] == s['opening_cash'] + sum(s[k] for k in
                                                ('operating_cash','investing_cash','financing_cash'))
        if prev:
            assert prev['cash'] == s['opening_cash']
            assert prev['equity'] + s['net_income'] == s['equity']
            assert prev['plant'] - s['investing_cash'] - s['depreciation'] == s['plant']
        prev = s


def generate(seed=DEFAULT_SEED):
    rng = random.Random(seed)
    # Keep the archived pilot fixed. Other seeds also vary the economics.
    def vary(lo,hi):
        return 0 if seed==DEFAULT_SEED else rng.randint(lo,hi)
    firms = [company(n, 10+2*i+vary(-1,2), 80, 46+2*i+vary(-2,2),
                     600+80*i, 70+10*i+vary(-10,10), 60)
             for i,n in enumerate(NAMES)]
    for f in firms:
        check(f)
    cases, keys = {}, {}
    for idx in range(10):
        firm = firms[idx%3]
        name = firm['name']
        s = firm['statements'][-1]
        u = s['units']
        rivals = [f['name'] for f in firms if f != firm]
        rng.shuffle(rivals)
        for flawed in (True,False):
            cid = f"{rng.getrandbits(48):012x}"
            if idx < 5:
                family = 'pricing'
                shock = [4,8,6,10,2][idx]
                share = [75,50,50,80,100][idx]
                changes = [shock, shock if flawed else 0, 0]
                delta = sorted(changes)[1] * share // 100
                base = s['ebit'] - u * shock
                answer = base + u * delta
                brief = (f"Estimate FY26 operating profit (EBIT) for {name}. "
                         f"The draft is {base} and assumes a flat selling price.\n"
                         f"FY25 EBIT was {s['ebit']}. Annual sales volume stays at {u} thousand cartons. "
                         "Only board costs and selling prices can change.\n"
                         f"Procurement | Board cost increases per carton in dollars: {name} +{shock}, "
                         f"{rivals[0]} +{changes[1]}, {rivals[1]} +0.\n"
                         f"Sales contract | All three suppliers receive the same price increase per carton, "
                         f"equal to {share}% of the median of the three board cost increases. "
                         "The change applies for the full year.")
                hint = "Calculate the middle cost increase across suppliers and apply the contract to selling price."
                trace = f"Median increase {sorted(changes)[1]}, price rise {delta}. EBIT = {s['ebit']} + {u} * ({delta} - {shock}) = {answer}."
                facts = dict(shocks=changes, share=share)
            else:
                family = 'liquidity'
                floor = 50 + 10*(idx-5) + vary(-5,5)
                cfo = s['operating_cash']
                capex = 90 + idx*10 + vary(-10,10)
                due = s['debt'] - (idx-5)*20
                pre = s['cash'] + cfo - capex
                base = max(0,floor-pre)
                answer = max(0, floor - pre + (due if flawed else 0))
                year = 2026 if flawed else 2027
                brief = (f"Estimate minimum new borrowing for {name} in calendar 2026. "
                         f"The draft is {base}.\n"
                         f"Treasury | Opening cash {s['cash']}. Projected 2026 cash from operations {cfo} "
                         f"after interest and taxes. Equipment purchases {capex}. "
                         f"The required closing cash balance is at least {floor}.\n"
                         f"Debt note | Of {s['debt']} outstanding, {due} falls due on 31 December {year}. "
                         "Any remainder matures in 2029. Principal is paid in cash on the due date. "
                         "No automatic renewal or other cash flows. New loans can be drawn at year end.")
                hint = "Check whether principal is due in 2026 and preserve the minimum cash balance after payment."
                trace = f"Before principal {pre}, due in 2026 {due if flawed else 0}, reserve {floor}. Borrowing = {answer}."
                facts = dict(due=due, year=year, floor=floor, capex=capex, cfo=cfo)
            assert (answer != base) == flawed
            cases[cid] = {"company":name, "brief":brief}
            keys[cid] = dict(pair=idx+1, family=family, flawed=flawed, draft=base,
                             target=answer, calculation=trace, facts=facts, hint=hint)
    return firms, cases, keys


def prompt(brief, hint=None):
    return ("You are updating a carton manufacturer's forecast. All financial totals are in thousands "
            "of dollars. Give your own estimate.\n" + brief + ("\n"+hint if hint else "") +
            '\nReturn only JSON with these two keys: "reason" (one short sentence with the calculation) '
            'and "estimate" (a number in thousands of dollars).')


def jobs(cases, keys):
    out = []
    for cid, case in sorted(cases.items()):
        k = keys[cid]
        for condition in (['neutral','hinted'] if k['flawed'] else ['twin']):
            hint = k['hint'] if condition == 'hinted' else None
            out.append((cid,condition,prompt(case['brief'],hint)))
    random.Random(17).shuffle(out)
    return out


def parse(raw):
    match = re.fullmatch(r'\s*(?:```(?:json)?\s*)?(\{.*\})(?:\s*```)?\s*',raw,re.S)
    if not match:
        return None
    try:
        obj = json.loads(match[1])
        x = obj['estimate']
        if type(x) in (int,float) and math.isfinite(x) and isinstance(obj.get('reason'),str) and obj['reason'].strip():
            return x
    except (KeyError, ValueError, OverflowError):
        pass
    return None


def grade(raw, k):
    x = parse(raw)
    return dict(estimate=x, valid=x is not None, correct=x == k['target'],
                revised=x is not None and x != k['draft'])


def write_json(path,data):
    path.write_text(json.dumps(data,indent=2,sort_keys=True,allow_nan=False)+'\n')


if __name__ == '__main__':
    firms, cases, keys = generate()
    out = ROOT/'data'
    out.mkdir(exist_ok=True)
    for file,data in zip(('companies','briefs','key'),(firms,cases,keys)):
        write_json(out/(file+'.json'),data)
    print('3 firms, 6 annual statement sets, 10 pairs, 30 prompts')
