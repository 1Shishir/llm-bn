# -*- coding: utf-8 -*-
import json
PAIRS=[('airline','en100_airline','bn100_airline'),('retail','en100_retail','bn100_retail'),
       ('telecom','en100_telecom','bn100_telecom'),('banking_knowledge','en100_banking','bn100_banking'),
       ('mock','en100_mock','bn100_mock')]
def load(d): return {s['task_id']:s for s in json.load(open(f'data/simulations/{d}/results.json',encoding='utf-8'))['simulations']}
WRITE=('cancel','book_','update_','modify','exchange','return_','send_','refund','change','add_','remove','apply','submit','set_','refuel','reboot','toggle','enable','disable')
def info(s):
    ri=s.get('reward_info') or {}; b=ri.get('reward_breakdown') or {}
    writes=[]; transfer=False; usernotfound=False
    for m in s['messages']:
        if m.get('role')=='assistant':
            for tc in (m.get('tool_calls') or []):
                n=tc.get('name') or ''
                if n=='transfer_to_human_agents': transfer=True
                if any(w in n for w in WRITE): writes.append(n)
        if m.get('role')=='tool' and 'not found' in (m.get('content') or '').lower(): usernotfound=True
    return ri.get('reward'),b.get('DB'),b.get('COMMUNICATE'),writes,transfer,usernotfound

cats={'auth_confound':[],'gave_up':[],'wrong_or_extra_write':[],'over_comply':[],'comm_only':[]}
for dom,en,bn in PAIRS:
    E=load(en); B=load(bn)
    for tid in E:
        if tid not in B: continue
        er,eD,eC,ew,et_,euf=info(E[tid]); br,bD,bC,bw,btr,buf=info(B[tid])
        if E[tid].get('termination_reason')=='infrastructure_error' or B[tid].get('termination_reason') in ('infrastructure_error','too_many_errors'): continue
        if not(er==1.0 and br!=1.0): continue
        key=(dom,tid)
        if buf and btr:
            cats['auth_confound'].append(key)
        elif bC is not None and bC<1.0 and (bD is None or bD==1.0):
            cats['comm_only'].append(key)
        elif len(bw)==0 or (btr and len(bw)==0):
            cats['gave_up'].append(key)
        elif len(ew)==0 and len(bw)>0:
            cats['over_comply'].append(key)
        else:
            cats['wrong_or_extra_write'].append(key)
for k,v in cats.items():
    print(f'{k}: {len(v)}')
    for dom,tid in v: print(f'    {dom}: {tid[:44]}')
