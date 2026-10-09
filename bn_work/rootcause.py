# -*- coding: utf-8 -*-
import json
PAIRS=[('airline','en100_airline','bn100_airline'),('retail','en100_retail','bn100_retail'),
       ('telecom','en100_telecom','bn100_telecom'),('banking_knowledge','en100_banking','bn100_banking'),
       ('mock','en100_mock','bn100_mock')]
def load(d): return {s['task_id']:s for s in json.load(open(f'data/simulations/{d}/results.json',encoding='utf-8'))['simulations']}
def rinfo(s):
    ri=s.get('reward_info') or {}; b=ri.get('reward_breakdown') or {}
    return ri.get('reward'),b.get('DB'),b.get('COMMUNICATE'),s.get('termination_reason'),ri
def acts(s):
    out=[]
    for m in s['messages']:
        if m.get('role')=='assistant':
            for tc in (m.get('tool_calls') or []):
                a=tc.get('arguments',{})
                out.append((tc.get('name'), {k:a[k] for k in list(a)[:4]}))
    return out
def write_actions(s):
    return [f"{n}({json.dumps(a,ensure_ascii=False)})" for n,a in acts(s)]
def last_user(s):
    us=[m for m in s['messages'] if m.get('role')=='user' and (m.get('content') or '').strip()]
    return us[-1]['content'][:200] if us else ''

report={}
for dom,en,bn in PAIRS:
    E=load(en); B=load(bn); report[dom]=[]
    for tid in E:
        if tid not in B: continue
        er,eD,eC,et,eri=rinfo(E[tid]); br,bD,bC,bt,bri=rinfo(B[tid])
        if et=='infrastructure_error' or bt in ('infrastructure_error','too_many_errors'): continue
        if er==1.0 and br!=1.0:
            # write-type actions only (DB-changing) to spotlight divergence
            WRITE=('cancel','book','update','modify','exchange','return','send','refund','transfer_','change','add_','remove','apply','submit','set_','refuel','reboot','toggle','enable','disable')
            ea=[x for x in write_actions(E[tid]) if any(w in x for w in WRITE)]
            ba=[x for x in write_actions(B[tid]) if any(w in x for w in WRITE)]
            report[dom].append({'tid':tid,'EN':{'DB':eD,'C':eC},'BN':{'DB':bD,'C':bC,'term':bt},
                'EN_writes':ea,'BN_writes':ba,
                'BN_comm':bri.get('communicate_checks'),'BN_nl':bri.get('nl_assertions')})
json.dump(report,open('../bn_work/rootcause.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
# print summary
for dom,items in report.items():
    print(f"\n########## {dom}: {len(items)} EN-pass->BN-fail ##########")
    for it in items[:6]:
        print(f"\n-- {dom} task {it['tid'][:38]}  EN(DB={it['EN']['DB']},C={it['EN']['C']}) BN(DB={it['BN']['DB']},C={it['BN']['C']},term={it['BN']['term']})")
        print("   EN write-actions:", it['EN_writes'] or '(none)')
        print("   BN write-actions:", it['BN_writes'] or '(none)')
