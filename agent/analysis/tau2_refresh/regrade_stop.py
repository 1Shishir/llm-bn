"""Symmetric premature-STOP detector on stored tau2 trajectories.
suspect = termination user_stop AND a required WRITE action unmet AND the last agent message before the STOP
was text-only (no tool call), i.e. the user ended the chat before the agent could execute. Applied to EN and BN alike;
a task pair is dropped if suspect in EITHER language."""
import json,glob,os,re,pandas as pd
from scipy.stats import binomtest
R="."; O=f"{R}/agent/analysis/tau2_refresh"
rows=[]
for root in ("benchmarks/tau2-bench","benchmarks/tau2-bench-bn"):
    for p in glob.glob(f"{R}/{root}/data/simulations/*/results.json"):
        run=os.path.basename(os.path.dirname(p))
        if run.startswith(("smoke","bn_smoke","s3_","2026")): continue
        j=json.load(open(p,encoding="utf8")); agent=(j["info"].get("agent_info") or {}).get("llm","")
        model="gemma" if "gemma" in agent else "oss" if "gpt-oss" in agent else None
        if not model: continue
        dom=j["info"]["environment_info"]["domain_name"]; dom={"banking_knowledge":"banking"}.get(dom,dom)
        lang="BN" if re.search(r"(^|_)bn",run) else "EN"
        for s in j["simulations"]:
            ri=s.get("reward_info") or {}
            if "error" in str(s.get("termination_reason")).lower() or ri.get("reward") is None: continue
            ms=s["messages"]; stop=str(s.get("termination_reason"))=="user_stop"
            called={(tc.get("name") or "") for m in ms if m["role"] in ("assistant","user") for tc in (m.get("tool_calls") or [])}
            unmet=[a for a in (ri.get("action_checks") or []) if not a.get("action_match")]
            never=[a for a in unmet if (a.get("action") or {}).get("name") not in called and a.get("tool_type","write")!="read"]
            last_agent=next((m for m in ms[::-1] if m["role"]=="assistant"),None)
            textonly=bool(last_agent) and not last_agent.get("tool_calls")
            askq=textonly and ("?" in (last_agent.get("content") or "")[-300:] or "?" in (last_agent.get("content") or "")[-300:])
            ustop=next((m for m in ms[::-1] if m["role"]=="user"),None); short=bool(ustop) and len(ustop.get("content") or "")<250
            sus=bool(stop and ri["reward"]<1 and never and askq and short)
            rows.append(dict(model=model,lang=lang,domain=dom,task_id=str(s["task_id"]),run=run,reward=ri["reward"],stop=stop,n_unmet=len(never),suspect=sus))
d=pd.DataFrame(rows).drop_duplicates(["model","lang","domain","task_id","run"]); d.to_pickle(f"{O}/regrade_stop.pkl")
print(d.groupby(["model","lang"]).agg(n=("reward","size"),stops=("stop","sum"),suspect=("suspect","sum")))
w=pd.read_pickle(f"{O}/paired_current.pkl"); w=w[(w.domain!="mock")&w.outcome.isin(["PP","PF","FP","FF"])]
# pick the run used in the pair
d2=d.set_index(["model","lang","domain","task_id","run"]).suspect
def sus(r,l): return bool(d2.get((r.model,l,r.domain,r.task_id,getattr(r,"run_"+l)),False))
w["sus_EN"]=[sus(r,"EN") for r in w.itertuples()]; w["sus_BN"]=[sus(r,"BN") for r in w.itertuples()]
def st(x):
    e=x.EN=="PASS"; b=x.BN=="PASS"; pf=int((e&~b).sum()); fp=int((~e&b).sum())
    return dict(n=len(x),EN=round(e.mean(),3),BN=round(b.mean(),3),gap_pp=round(100*(e.mean()-b.mean()),1),PF=pf,FP=fp,p=round(binomtest(pf,pf+fp,.5).pvalue,4) if pf+fp else 1)
out=[]
for m in("gemma","oss"):
    s=w[w.model==m]
    out.append(dict(model=m,filter="none",**st(s)))
    out.append(dict(model=m,filter="symmetric: drop if suspect in EN or BN",**st(s[~(s.sus_EN|s.sus_BN)])))
    out.append(dict(model=m,filter="one-sided: drop if suspect in BN only",**st(s[~s.sus_BN])))
    out.append(dict(model=m,filter="dropped pairs summary",n=int((s.sus_EN|s.sus_BN).sum()),EN=int(s.sus_EN.sum()),BN=int(s.sus_BN.sum())))
t=pd.DataFrame(out); print(t.to_string(index=False)); t.to_csv(f"{O}/regrade_stop_summary.csv",index=False)
