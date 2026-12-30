"""Bundle the pilot into one offline HTML file with no external resources."""
from stepback import ROOT, generate, jobs
from evaluate import score
import json

firms, cases, keys = generate()
data = []
for path in sorted((ROOT/'runs').glob('*.json')):
    record = json.loads(path.read_text())
    results = score(record,jobs(cases,keys),keys)
    for row in record['responses']:
        key = keys[row['id']]
        result = results[key['pair'],row['condition']]
        data.append(dict(model=record['meta']['model'],id=row['id'],condition=row['condition'],
                         estimate=result['estimate'],raw=row['raw']))
from diagnostic import compute, tasks
follow = []
for path in sorted((ROOT/'diagnostics').glob('*.json')):
    record = json.loads(path.read_text())
    work = list(tasks(cases,keys))
    assert [(r['id'],r['condition'],r['prompt']) for r in record['responses']]==work
    for r in record['responses']:
        cid=r['id']
        k=keys[cid]
        s=next(f['statements'][-1] for f in firms if f['name']==cases[cid]['company'])
        x=json.loads(r['raw'])['estimate']
        follow.append(dict(model=record['meta']['model'],id=cid,x=x,result=compute(k,s,x)))
bundle = dict(firms=firms,cases=cases,keys=keys,runs=data,follow=follow)
payload = json.dumps(bundle).replace('<',r'\u003c')
(ROOT/'StepBack.html').write_text((ROOT/'template.html').read_text().replace('/*BUNDLE*/',payload))
