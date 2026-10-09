# -*- coding: utf-8 -*-
import json, re, os, statistics as st
BN_RE = re.compile(r'[ঀ-৿]')
LAT_RE = re.compile(r'[A-Za-z]')
PAIRS=[('airline','en100_airline','bn100_airline'),('retail','en100_retail','bn100_retail'),
       ('telecom','en100_telecom','bn100_telecom'),('banking_knowledge','en100_banking','bn100_banking'),
       ('mock','en100_mock','bn100_mock')]

def load(d):
    return json.load(open(f'data/simulations/{d}/results.json',encoding='utf-8'))['simulations']

def sim_feats(s):
    ri=s.get('reward_info') or {}
    rb=ri.get('reward_breakdown') or {}
    f={'reward':ri.get('reward'),'DB':rb.get('DB'),'COMMUNICATE':rb.get('COMMUNICATE'),
       'term':s.get('termination_reason'),'dur':s.get('duration')}
    nl=ri.get('nl_assertions')
    f['nl_fail']= (0 if not nl else sum(1 for a in nl if not a.get('met',True)))
    na=ntc=nu=0; pt=ct=0
    bn_chars=lat_chars=0; bn_msgs=0; tool_args_latin=True
    for m in s['messages']:
        r=m.get('role')
        if r=='assistant':
            na+=1
            u=m.get('usage')
            if u: pt+=u['prompt_tokens']; ct+=u['completion_tokens']
            c=m.get('content') or ''
            if c:
                b=len(BN_RE.findall(c)); l=len(LAT_RE.findall(c))
                bn_chars+=b; lat_chars+=l
                if b>0: bn_msgs+=1
            for tc in (m.get('tool_calls') or []):
                ntc+=1
                args=json.dumps(tc.get('arguments',{}),ensure_ascii=False)
                if BN_RE.search(args): tool_args_latin=False
        elif r=='user': nu+=1
    f.update({'n_asst':na,'n_tool':ntc,'n_user':nu,'ptok':pt,'ctok':ct,'tot_tok':pt+ct,
              'bn_chars':bn_chars,'lat_chars':lat_chars,'bn_msgs':bn_msgs,'tool_args_latin':tool_args_latin})
    return f

data={}
for dom,en,bn in PAIRS:
    E={s['task_id']:sim_feats(s) for s in load(en)}
    B={s['task_id']:sim_feats(s) for s in load(bn)}
    data[dom]=(E,B)

# ---- 1. Paired flips ----
print("="*70); print("PAIRED OUTCOME FLIPS (same task, EN vs BN)"); print("="*70)
flips={'EN_pass_BN_fail':[],'EN_fail_BN_pass':[],'both_pass':0,'both_fail':0}
for dom,(E,B) in data.items():
    for tid in E:
        if tid not in B: continue
        ep=E[tid]['reward']==1.0; bp=B[tid]['reward']==1.0
        if ep and not bp: flips['EN_pass_BN_fail'].append((dom,tid,E[tid],B[tid]))
        elif bp and not ep: flips['EN_fail_BN_pass'].append((dom,tid,E[tid],B[tid]))
        elif ep and bp: flips['both_pass']+=1
        else: flips['both_fail']+=1
print(f"EN pass / BN fail : {len(flips['EN_pass_BN_fail'])}   <-- Bangla-induced regressions")
print(f"EN fail / BN pass : {len(flips['EN_fail_BN_pass'])}")
print(f"both pass         : {flips['both_pass']}")
print(f"both fail         : {flips['both_fail']}")

# ---- 2. Failure-type decomposition among EN-pass/BN-fail ----
print("\n"+"="*70); print("WHY DID BANGLA REGRESS? (on the EN-pass/BN-fail tasks)"); print("="*70)
db_only=comm_only=both=other=0
for dom,tid,e,b in flips['EN_pass_BN_fail']:
    dbf = b['DB'] is not None and b['DB']<1.0
    cof = b['COMMUNICATE'] is not None and b['COMMUNICATE']<1.0
    if dbf and cof: both+=1
    elif dbf: db_only+=1
    elif cof: comm_only+=1
    else: other+=1
print(f"DB-check failed only      : {db_only}  (wrong/unauthorized DB-changing actions)")
print(f"COMMUNICATE failed only   : {comm_only} (failed to convey required info)")
print(f"both DB & COMMUNICATE fail : {both}")
print(f"other (nl/env only)       : {other}")

# ---- 3. Termination-reason shift ----
print("\n"+"="*70); print("TERMINATION REASON: EN vs BN (all 100)"); print("="*70)
from collections import Counter
tE=Counter(); tB=Counter()
for dom,(E,B) in data.items():
    for tid in E:
        tE[E[tid]['term']]+=1
        if tid in B: tB[B[tid]['term']]+=1
allk=set(tE)|set(tB)
print('%-28s %6s %6s'%('reason','EN','BN'))
for k in sorted(allk): print('%-28s %6d %6d'%(k,tE[k],tB[k]))

# ---- 4. Conversation length & tokens (paired means) ----
print("\n"+"="*70); print("DIALOGUE LENGTH & TOKENS (mean per task)"); print("="*70)
def agg(key):
    e=[E[t][key] for dom,(E,B) in data.items() for t in E]
    b=[B[t][key] for dom,(E,B) in data.items() for t in B]
    return st.mean(e),st.mean(b)
for key in ['n_asst','n_tool','n_user','tot_tok','dur']:
    me,mb=agg(key); print('%-10s EN=%.1f  BN=%.1f  (BN/EN=%.2f)'%(key,me,mb,mb/me if me else 0))

# ---- 5. Language fidelity (BN side) ----
print("\n"+"="*70); print("BANGLA LANGUAGE FIDELITY (agent side, BN runs)"); print("="*70)
tot_bn_chars=tot_lat=both_args_ok=total=0; msgs_with_bn=0; msgs_total=0
for dom,(E,B) in data.items():
    for tid,b in B.items():
        total+=1
        tot_bn_chars+=b['bn_chars']; tot_lat+=b['lat_chars']
        if b['tool_args_latin']: both_args_ok+=1
        msgs_with_bn+=b['bn_msgs']; msgs_total+=b['n_asst']
ratio=tot_bn_chars/(tot_bn_chars+tot_lat) if (tot_bn_chars+tot_lat) else 0
print(f"agent chars Bangla : {ratio*100:.1f}%  (rest Latin = IDs/codes/tool terms, expected)")
print(f"tasks where ALL tool-call args stayed Latin/English: {both_args_ok}/{total}")
print(f"assistant msgs containing Bangla: {msgs_with_bn}/{msgs_total}")
