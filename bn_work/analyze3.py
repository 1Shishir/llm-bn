# -*- coding: utf-8 -*-
import json, statistics as st
PAIRS=[('airline','en100_airline','bn100_airline'),('retail','en100_retail','bn100_retail'),
       ('telecom','en100_telecom','bn100_telecom'),('banking_knowledge','en100_banking','bn100_banking'),
       ('mock','en100_mock','bn100_mock')]
def load(d): return json.load(open(f'data/simulations/{d}/results.json',encoding='utf-8'))['simulations']
def feats(s):
    ri=s.get('reward_info') or {}; b=ri.get('reward_breakdown') or {}
    na=ntc=0
    for m in s['messages']:
        if m.get('role')=='assistant':
            na+=1; ntc+=len(m.get('tool_calls') or [])
    return {'r':ri.get('reward'),'DB':b.get('DB'),'C':b.get('COMMUNICATE'),'na':na,'ntc':ntc,'term':s.get('termination_reason')}

# On EN-pass/BN-fail tasks: is BN trajectory shorter than EN? (paired)
en_steps=[]; bn_steps=[]; en_tc=[]; bn_tc=[]; examples=[]
for dom,en,bn in PAIRS:
    E={s['task_id']:feats(s) for s in load(en)}; B={s['task_id']:feats(s) for s in load(bn)}
    for tid in E:
        if tid not in B: continue
        if E[tid]['term']=='infrastructure_error' or B[tid]['term'] in ('infrastructure_error','too_many_errors'): continue
        if E[tid]['r']==1.0 and B[tid]['r']!=1.0:
            en_steps.append(E[tid]['na']); bn_steps.append(B[tid]['na'])
            en_tc.append(E[tid]['ntc']); bn_tc.append(B[tid]['ntc'])
            if len(examples)<8:
                examples.append((dom,tid,E[tid],B[tid]))
print("On EN-pass / BN-fail tasks (paired, n=%d):"%len(en_steps))
print("  mean assistant turns  EN=%.1f  BN=%.1f"%(st.mean(en_steps),st.mean(bn_steps)))
print("  mean tool calls       EN=%.1f  BN=%.1f"%(st.mean(en_tc),st.mean(bn_tc)))
shorter=sum(1 for a,b in zip(en_steps,bn_steps) if b<a)
fewer_tc=sum(1 for a,b in zip(en_tc,bn_tc) if b<a)
print("  BN had FEWER turns than EN on %d/%d of these"%(shorter,len(en_steps)))
print("  BN made FEWER tool calls than EN on %d/%d"%(fewer_tc,len(en_tc)))
print("\nExample regression tasks (EN pass -> BN fail):")
for dom,tid,e,b in examples:
    print(f"  [{dom}] {tid[:40]}  EN(DB={e['DB']},C={e['C']},tc={e['ntc']}) -> BN(DB={b['DB']},C={b['C']},tc={b['ntc']})")
