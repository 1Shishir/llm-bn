# -*- coding: utf-8 -*-
import json
def load(d): return {s['task_id']:s for s in json.load(open(f'data/simulations/{d}/results.json',encoding='utf-8'))['simulations']}
def turns(s,maxc=260):
    for m in s['messages']:
        r=m.get('role'); c=(m.get('content') or '').strip()
        tc=m.get('tool_calls') or []
        if r=='user' and c: yield('USER',c[:maxc])
        elif r=='assistant':
            if c: yield('AGENT',c[:maxc])
            for t in tc: yield('ACT',f"{t.get('name')}({json.dumps(t.get('arguments',{}),ensure_ascii=False)[:160]})")
        elif r=='tool' and c: yield('RESULT',c[:200])

def show(dom,endir,bndir,tid,label):
    print('\n'+'='*78); print(f'{label}  [{dom} task {tid}]'); print('='*78)
    for who,txt in [('EN',endir),('BN',bndir)]:
        s=load(txt)[tid]
        ri=s.get('reward_info') or {}; b=ri.get('reward_breakdown') or {}
        print(f'\n--- {who}: reward={ri.get("reward")} breakdown={b} ---')
        for kind,t in turns(s):
            print(f'  [{kind}] {t}')

# retail 5: authentication divergence
show('retail','en100_retail','bn100_retail','5','AUTH FAILURE (same user info)')

print("\n\n################ BN SIDE ONLY, retail 5 ################")
s=load('bn100_retail')['5']
for kind,t in turns(s,300):
    print(f'[{kind}] {t}')

for tid,lab in [('9','AIRLINE 9 over-cancel'),('16','AIRLINE 16 wrong flights')]:
    print(f"\n\n######## BN {lab} ########")
    s=load('bn100_airline')[tid]
    # print only agent text + acts + key results near the write action
    for kind,t in turns(s,240):
        if kind in ('ACT','AGENT','USER'):
            print(f'[{kind}] {t}')
