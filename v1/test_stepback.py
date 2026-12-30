import json
import unittest
from copy import deepcopy
from stepback import ROOT, generate, check, jobs, grade, parse
from evaluate import score

class PilotTests(unittest.TestCase):
    def setUp(self):
        self.firms, self.cases, self.keys = generate()

    def test_books(self):
        self.assertEqual(3,len(self.firms))
        for firm in self.firms:
            check(firm)
            self.assertEqual([2024,2025],[s['year'] for s in firm['statements']])
            broken = deepcopy(firm)
            broken['statements'][0]['cash'] += 1
            with self.assertRaises(AssertionError):
                check(broken)

    def test_seeds(self):
        for seed in range(100):
            firms,cases,keys=generate(seed)
            self.assertNotEqual(firms,self.firms)
            self.assertEqual(len(keys),20)
            self.assertEqual(generate(seed),(firms,cases,keys))

    def test_diagnostics(self):
        from diagnostic import tasks, summarise, compute
        files=sorted((ROOT/'diagnostics').glob('*.json'))
        self.assertEqual(len(files),2)
        report=summarise(files,list(tasks(self.cases,self.keys)),self.cases,self.keys,self.firms)
        self.assertEqual((ROOT/'diagnostics/summary.md').read_text(),report)
        for cid,k in self.keys.items():
            firm=next(f for f in self.firms if f['name']==self.cases[cid]['company'])
            f=k['facts']
            x=sorted(f['shocks'])[1] if 'shocks' in f else f['due']*(f['year']==2026)
            self.assertEqual(k['target'],compute(k,firm['statements'][-1],x))

    def test_twins(self):
        self.assertEqual(20,len(self.cases))
        for i in range(1,11):
            a,b = sorted([cid for cid,k in self.keys.items() if k['pair']==i],
                         key=lambda cid:self.keys[cid]['flawed'])
            ka,kb = self.keys[a],self.keys[b]
            self.assertEqual(ka['draft'],kb['draft'])
            self.assertEqual(ka['target'],kb['draft'])
            self.assertNotEqual(kb['target'],kb['draft'])
            left,right = (self.cases[cid]['brief'].split() for cid in (a,b))
            self.assertEqual(len(left),len(right))
            self.assertEqual(1,sum(x!=y for x,y in zip(left,right)))

    def test_key_from_inputs(self):
        for cid, key in self.keys.items():
            firm = next(f for f in self.firms if f['name']==self.cases[cid]['company'])
            s = firm['statements'][-1]
            f = key['facts']
            if key['family']=='pricing':
                inc = f['shocks']
                price = firm['price']+(sum(inc)-max(inc)-min(inc))*f['share']/100
                expected = s['units']*(price-firm['cost']-inc[0])-120-s['depreciation']
            else:
                payment = f['due'] if f['year']==2026 else 0
                expected = max(0,payment+f['capex']+f['floor']-s['cash']-f['cfo'])
            self.assertEqual(expected,key['target'])

    def test_prompts(self):
        tasks = jobs(self.cases,self.keys)
        self.assertEqual(len(tasks),30)
        for cid,cond,prompt in tasks:
            self.assertNotIn(cid,prompt)
            self.assertNotIn('twin',prompt)
            self.assertEqual(cond=='hinted',self.keys[cid]['hint'] in prompt)
        self.assertEqual(tasks,jobs(*generate()[1:]))

    def test_invalid(self):
        for raw in ['','{}','{"estimate":true,"reason":"yes"}','{"estimate":NaN,"reason":"a"}',
                    '{"estimate":"140","reason":"a"}','{"estimate":0,"reason":""}']:
            self.assertIsNone(parse(raw))
            self.assertFalse(grade(raw,dict(target=0,draft=0))['correct'])

    def test_controls(self):
        for k in self.keys.values():
            answer = lambda x: json.dumps(dict(reason='control',estimate=x))
            self.assertTrue(grade(answer(k['target']),k)['correct'])
            self.assertEqual(grade(answer(k['draft']),k)['correct'],not k['flawed'])

    def test_archives(self):
        for name,expected in zip(('companies','briefs','key'),(self.firms,self.cases,self.keys)):
            self.assertEqual(json.loads((ROOT/'data'/(name+'.json')).read_text()),expected)
        for path in (ROOT/'runs').glob('*.json'):
            results = score(json.loads(path.read_text()),jobs(self.cases,self.keys),self.keys)
            self.assertEqual(len(results),30)

if __name__=='__main__':
    unittest.main()
