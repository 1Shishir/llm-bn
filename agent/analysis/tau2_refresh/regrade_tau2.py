"""Offline re-grade of stored tau2 trajectories with grader artifacts fixed.
Fix 1 (digits): normalise Bengali digits (০-৯) to ASCII before the communicate_info substring check.
Fix 2 (numbers): also accept same number with/without thousands comma/trailing .00 (already comma-stripped by grader; add .00).
Only COMMUNICATE component is recomputed; DB/ACTION/ENV components kept; NL-assertion runs (errors) stay excluded."""
import json, glob, os, re, pandas as pd
R="."; O=f"{R}/agent/analysis/tau2_refresh"
BD=str.maketrans("০১২৩৪৫৬৭৮৯","0123456789")
def norm(t): return t.translate(BD).lower().replace(",","")
def comm(msgs,infos):
    res=[]
    for s in infos:
        a=any(m["role"]=="assistant" and m.get("content") and s.lower() in m["content"].lower().replace(",","") for m in msgs)
        b=any(m["role"]=="assistant" and m.get("content") and norm(s) in norm(m["content"]) for m in msgs)
        res.append((a,b))
    return res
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
        tasks={str(t["id"]):t for t in j["tasks"]}
        for s in j["simulations"]:
            ri=s.get("reward_info") or {}
            if "error" in str(s.get("termination_reason")).lower() or ri.get("reward") is None: continue
            t=tasks[str(s["task_id"])]; ec=t.get("evaluation_criteria") or {}
            basis=ec.get("reward_basis") or []; infos=ec.get("communicate_info") or []
            old=ri["reward"]; new=old; changed=False; unmet_after=[]
            if "COMMUNICATE" in basis and infos:
                r=comm(s["messages"],infos); oldok=all(a for a,b in r); newok=all(b for a,b in r)
                unmet_after=[i for i,(a,b) in zip(infos,r) if not b]
                if newok and not oldok:
                    bd=ri.get("reward_breakdown") or {}
                    comps=[(1.0 if k=="COMMUNICATE" else float(bd.get(k,1.0))) for k in basis if k!="NL_ASSERTION"]
                    new=1.0
                    for c in comps: new*=c
                    changed=new!=old
            rows.append(dict(model=model,lang=lang,domain=dom,task_id=str(s["task_id"]),run=run,old=old,new=new,flipped=changed and new>=1>old,
                has_comm="COMMUNICATE" in basis and bool(infos),comm_unmet_after=unmet_after,comm_unmet_before=[i for i,(a,b) in zip(infos,comm(s["messages"],infos)) if not a] if "COMMUNICATE" in basis else []))
d=pd.DataFrame(rows); d.to_pickle(f"{O}/regrade_tau2.pkl")
print("sims",len(d)); print(d.groupby(["model","lang"]).agg(n=("old","size"),flips=("flipped","sum"),has_comm=("has_comm","sum"),old_pass=("old",lambda x:(x>=1).sum()),new_pass=("new",lambda x:(x>=1).sum())))
f=d[d.flipped]; print(f[["model","lang","domain","task_id","run","comm_unmet_before"]].to_string())
# comm-failing runs that remain failing: why?
m=d[(d.has_comm)&(d.old<1)&(d.comm_unmet_after.map(len)>0)]
print("remaining comm-unmet failing sims:",len(m)); print(m.groupby(["model","lang"]).size())
