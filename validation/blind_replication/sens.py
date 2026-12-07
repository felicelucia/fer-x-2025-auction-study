import json,collections,sys
sys.argv=['x']
from pathlib import Path
exec(open(Path(__file__).resolve().parent/'clearing.py').read().split('# Art.7 c.3')[0])
for o in offers: o['p']=price(o['r'])
cnt=collections.defaultdict(list)
for i,o in enumerate(offers): cnt[key(o)].append((i+1,o['code'],o['dt']))
print([v for v in cnt.values() if len(v)>1])
def run(qf,rule):
    Q=0;n=0
    for o in offers:
        q=qf(o); d=demand(Q) if rule=='before' else demand(Q+q)
        if d is not None and o['p']<=d: Q+=q;n+=1
        else: break
    return n,Q
print('quota,before',run(lambda o:o['qMW'],'before'))
print('quota,after',run(lambda o:o['qMW'],'after'))
print('Pn,before',run(lambda o:o['pn']/1000,'before'))
print('pcum,before',run(lambda o:o['pcum']/1000,'before'))
print('rounded price 3dp same?', len({round(o['p'],3) for o in offers})==len({o['r'] for o in offers}))
# distinct rebates mapping to same 3dp-rounded price?
m=collections.defaultdict(set)
for o in offers: m[round(o['p'],3)].add(o['r'])
print('collisions',[ (k,v) for k,v in m.items() if len(v)>1][:5])
i=473; print('Q before last',sum(o['qMW'] for o in offers[:473]),'last q',offers[473]['qMW'], 'pn/pcum diff count A', sum(1 for o in T['A'] if o['pn']!=o['pcum']), sum(1 for o in T['A'] if o['q']!=o['pn']))
