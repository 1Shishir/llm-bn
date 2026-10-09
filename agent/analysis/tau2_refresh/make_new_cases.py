import pandas as pd, json, os
R="."
w=pd.read_pickle(f"{R}/agent/analysis/tau2_refresh/paired_current.pkl")
a=pd.read_pickle(f"{R}/agent/analysis/tau2_refresh/all_sims.pkl")
n=pd.read_excel(f"{R}/agent/analysis/inputs/step4_all_trace_notes.xlsx")
lab=set(zip(n.domain,n.task_id.astype(str),n.model))
pf=w[(w.outcome=="PF")&(w.domain!="mock")]
pf=pf[[(d,t,m) not in lab for d,t,m in zip(pf.domain,pf.task_id,pf.model)]]
def trace(model,lang,dom,tid,run):
    r=a[(a.model==model)&(a.lang==lang)&(a.domain==dom)&(a.task_id==tid)&(a.run==run)&(~a.err)].iloc[0]
    return f"{R}/{r.root}/data/simulations/{run}/traces/trace_{int(r.idx)}_t0.txt", f"{R}/{r.root}/data/simulations/{run}/results.json", int(r.idx)
cases=[]
for i,r in enumerate(pf.itertuples(),1):
    et,er,ei=trace(r.model,"EN",r.domain,r.task_id,r.run_EN); bt,br,bi=trace(r.model,"BN",r.domain,r.task_id,r.run_BN)
    cases.append(dict(case=f"N{i:02d}",domain=r.domain,task_id=r.task_id,model=r.model,en_run=r.run_EN,bn_run=r.run_BN,
        en_trace=et,bn_trace=bt,en_exists=os.path.exists(et),bn_exists=os.path.exists(bt),en_results=er,en_idx=ei,bn_results=br,bn_idx=bi))
json.dump(cases,open(f"{R}/agent/analysis/tau2_refresh/new_cases_manifest.json","w",encoding="utf8"),indent=1,ensure_ascii=False)
print(len(cases),[ (c['case'],c['en_exists'],c['bn_exists']) for c in cases if not (c['en_exists'] and c['bn_exists'])])
