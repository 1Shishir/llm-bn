# -*- coding: utf-8 -*-
import json
PAIRS=[('airline','en100_airline','bn100_airline'),('retail','en100_retail','bn100_retail'),
       ('telecom','en100_telecom','bn100_telecom'),('banking_knowledge','en100_banking','bn100_banking'),
       ('mock','en100_mock','bn100_mock')]
def load(d): return json.load(open(f'data/simulations/{d}/results.json',encoding='utf-8'))['simulations']
def rb(s):
    ri=s.get('reward_info') or {}; b=ri.get('reward_breakdown') or {}
    return ri.get('reward'),b.get('DB'),b.get('COMMUNICATE')

# per-domain paired flips + exclude infra errors
print("PER-DOMAIN PAIRED FLIPS (excluding infra_error tasks on either side)")
print('%-18s %5s %5s %5s %5s %5s'%('domain','EP_BF','EF_BP','both_p','both_f','n_excl'))
tot=[0,0,0,0]
for dom,en,bn in PAIRS:
    E={s['task_id']:s for s in load(en)}; B={s['task_id']:s for s in load(bn)}
    a=b=c=d=excl=0
    for tid in E:
        if tid not in B: continue
        if E[tid].get('termination_reason')=='infrastructure_error' or B[tid].get('termination_reason') in ('infrastructure_error','too_many_errors'):
            excl+=1; continue
        ep=rb(E[tid])[0]==1.0; bp=rb(B[tid])[0]==1.0
        if ep and not bp: a+=1
        elif bp and not ep: b+=1
        elif ep and bp: c+=1
        else: d+=1
    tot[0]+=a;tot[1]+=b;tot[2]+=c;tot[3]+=d
    print('%-18s %5d %5d %5d %5d %5d'%(dom,a,b,c,d,excl))
print('%-18s %5d %5d %5d %5d'%('TOTAL',*tot))
n01,n10=tot[0],tot[1]
chi=(abs(n01-n10)-1)**2/(n01+n10)
print(f"\nMcNemar (clean, excl infra): b={n01} c={n10}  chi2={chi:.2f}  (chi2>3.84 => p<0.05; >6.63 => p<0.01)")

# EN-side failure decomposition (what fails in English too = language-independent)
print("\nEN-SIDE FAILURE DECOMPOSITION (all EN fails, language-independent view)")
dbf=cof=both=oth=0; total_fail=0
for dom,en,bn in PAIRS:
    for s in load(en):
        r,D,C=rb(s)
        if s.get('termination_reason')=='infrastructure_error': continue
        if r==1.0: continue
        total_fail+=1
        d=D is not None and D<1.0; c=C is not None and C<1.0
        if d and c: both+=1
        elif d: dbf+=1
        elif c: cof+=1
        else: oth+=1
print(f"EN fails (excl infra)={total_fail}: DB-only={dbf}, COMM-only={cof}, both={both}, other={oth}")
