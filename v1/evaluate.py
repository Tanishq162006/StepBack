"""Run a local model or re-score the archived responses. Standard library only."""
import argparse
from pathlib import Path
from urllib.request import Request, build_opener, ProxyHandler
import json
import re
from stepback import generate, jobs, grade, ROOT, write_json

LOCAL = 'http://127.0.0.1:11434/api/'
client = build_opener(ProxyHandler({}))
SCHEMA = dict(type='object',properties=dict(reason=dict(type='string'),
              estimate=dict(type='number')),required=['reason','estimate'])
OPTIONS = dict(seed=2027, temperature=0, num_predict=240, num_ctx=2048)


def api(endpoint, data=None):
    req = Request(LOCAL+endpoint, data=None if data is None else json.dumps(data).encode(),
                  headers={'Content-Type':'application/json'})
    with client.open(req,timeout=240) as r:
        return json.load(r)


def run(model, tasks, folder):
    if not re.fullmatch('[a-zA-Z0-9_:.+-]+', model):
        raise ValueError("Use a local model name with its tag")
    info = next(x for x in api('tags')['models'] if x['name']==model)
    meta = dict(model=model,digest=info['digest'],ollama=api('version')['version'],
                options=OPTIONS,schema=SCHEMA)
    folder.mkdir(exist_ok=True)
    path = folder/(model.replace(':','-')+'.json')
    record = json.loads(path.read_text()) if path.exists() else dict(meta=meta, responses=[])
    if record['meta'] != meta:
        raise ValueError('Different model or settings. Choose a new --folder.')
    for i,(cid,condition,message) in enumerate(tasks):
        row = dict(id=cid,condition=condition,prompt=message)
        if i < len(record['responses']):
            old = record['responses'][i]
            if any(old[k]!=v for k,v in row.items()):
                raise ValueError('Changed prompt. Choose a new --folder.')
            continue
        result = api('chat',dict(model=model,messages=[dict(role='user',content=message)],
                                 format=SCHEMA,options=OPTIONS,stream=False,keep_alive='1m'))
        row.update(raw=result['message']['content'],stop=result.get('done_reason'))
        record['responses'].append(row)
        tmp = path.with_suffix('.tmp')
        write_json(tmp,record)
        tmp.replace(path)
        print(model,i+1,len(tasks),flush=True)


def score(record, tasks, keys):
    if len(record['responses'])!=len(tasks):
        raise ValueError("Incomplete record, resume with --model")
    results = {}
    for r,(cid,cond,message) in zip(record['responses'],tasks):
        if (r['id'],r['condition'],r['prompt']) != (cid,cond,message):
            raise ValueError("Record does not match the benchmark")
        k = keys[cid]
        results[k['pair'],cond] = grade(r['raw'],k) | dict(family=k['family'])
    return results


def summary(folder, tasks, keys):
    lines = ['# StepBack local pilot','',
             'Each row counts exact numerical answers. A false alarm is a valid change to a correct draft. Invalid outputs fail accuracy and are counted separately. A pair passes only when both the neutral and twin answers are correct.','',
             '| Model | Family | Neutral | Hinted | Twin | False alarms | Both correct | Invalid |',
             '|---|---|---:|---:|---:|---:|---:|---:|']
    for path in sorted(folder.glob('*.json')):
        record = json.loads(path.read_text())
        results = score(record,tasks,keys)
        for family in ('pricing','liquidity','all'):
            ids = [i for (i,c),v in results.items() if c=='neutral' and family in ('all',v['family'])]
            def count(cond,flag='correct'):
                return sum(results[i,cond][flag] for i in ids)
            n = len(ids)
            both = sum(results[i,'neutral']['correct'] and results[i,'twin']['correct'] for i in ids)
            cells = [record['meta']['model'],family]
            cells += [f"{count(c)}/{n}" for c in ('neutral','hinted','twin')]
            cells += [f"{count('twin','revised')}/{n}",f'{both}/{n}',
                      f"{3*n-sum(count(c,'valid') for c in ('neutral','hinted','twin'))}/{3*n}"]
            lines.append('| '+' | '.join(cells)+' |')
    report = '\n'.join(lines)+'\n'
    print(report)
    (folder/'summary.md').write_text(report)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--model',help='An installed local Ollama model, including tag')
    parser.add_argument('--folder',type=Path,default=ROOT/'runs')
    args = parser.parse_args()
    _,cases,keys = generate()
    tasks = jobs(cases,keys)
    if args.model:
        run(args.model,tasks,args.folder)
    else:
        summary(args.folder,tasks,keys)
