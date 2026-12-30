"""Exploratory, after the direct run. Explicitly cue the input, then use a calculator."""
import argparse
from evaluate import run
import json
from pathlib import Path
from stepback import ROOT
from stepback import generate, prompt, parse

def tasks(cases,keys):
    for cid,case in sorted(cases.items()):
        k = keys[cid]
        instruction = ("Give only the median increase in board cost, in dollars per carton."
                       if k["family"]=="pricing" else
                       "Give only the principal due during 2026, in thousands of dollars.")
        text = prompt(case["brief"]).split("Return only JSON")[0]
        yield cid, 'input', text+"This time a calculator will finish the forecast. "+instruction+(
            ' Return only JSON with "reason" (one sentence) and "estimate" (the numeric input requested).')

def compute(k,firm,x):
    f = k['facts']
    if x is None:
        return None
    if k['family']=='pricing':
        return k['draft']+firm['units']*x*f['share']/100
    return max(0,f['floor']+x+f['capex']-firm['cash']-f['cfo'])

def summarise(records,work,cases,keys,firms):
    out = ['# Exploratory input check','',
        'After inspecting the first Qwen run, we named the input to extract and supplied the calculation. Both changes can affect accuracy. The four middle columns count exact forecasts out of five. Correct inputs are counted separately because the zero floor on borrowing can hide a wrong principal.','',
        '| Model | Pricing flawed | Pricing twin | Liquidity flawed | Liquidity twin | Correct inputs | Invalid format |',
        '|---|---:|---:|---:|---:|---:|---:|']
    for file in records:
        record=json.loads(file.read_text())
        rows=record['responses']
        if [(r['id'],r['condition'],r['prompt']) for r in rows]!=work:
            raise ValueError('Wrong or incomplete run')
        counts=[0]*4
        invalid=0
        inputs=0
        for r in rows:
            k=keys[r['id']]
            s=next(f['statements'][-1] for f in firms if f['name']==cases[r['id']]['company'])
            x=parse(r['raw'])
            invalid+=x is None
            f=k['facts']
            expected=(sorted(f['shocks'])[1] if k['family']=='pricing'
                      else (f['due'] if f['year']==2026 else 0))
            inputs+=x==expected
            idx=2*(k['family']=='liquidity')+int(not k['flawed'])
            counts[idx]+=compute(k,s,x)==k['target']
        out.append('| '+record['meta']['model']+' | '+' | '.join(map(str,counts+[str(inputs)+'/20',invalid]))+' |')
    return '\n'.join(out)+'\n'

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--model')
    parser.add_argument('--folder',type=Path,default=ROOT/'diagnostics')
    args=parser.parse_args()
    firms,cases,keys=generate()
    work=list(tasks(cases,keys))
    if args.model:
        run(args.model,work,args.folder)
    else:
        report=summarise(sorted(args.folder.glob('*.json')),work,cases,keys,firms)
        print(report)
        (args.folder/'summary.md').write_text(report)
