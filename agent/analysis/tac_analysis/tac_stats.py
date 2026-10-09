"""Pipeline §2/§11 on benchmarks/TheAgentCompany (gemma4:31b, 1 run per cell, up to 2 BN reruns)."""
import numpy as np, pandas as pd, json
from scipy.stats import binomtest, wilcoxon
R="."; O=f"{R}/agent/analysis/tac_analysis"
rng=np.random.default_rng(20261007)
d=pd.read_pickle(f"{O}/tac_runs.pkl")
SETS={"set1":"RocketChat/GitLab","set2":"ownCloud"}
# EN: one run per unique task; sde-install-go/openjdk appear in both sets -> keep both as repeats, primary = set2? use set1 for set1 tasks
en=d[d.lang=="EN"].copy(); bn=d[d.lang=="BN"].copy()
# primary BN = latest rerun if exists else first run (per part); 'first' = first run
def pick(df,which):
    out=[]
    for (t,part0),g in df.assign(part0=df.part.str.replace("_rerun","")).groupby(["task","part0"]):
        g=g.sort_values("part"); # 'set1' < 'set1_rerun'
        out.append(g.iloc[-1] if which=="latest" else g.iloc[0])
    return pd.DataFrame(out)
enp=pick(en,"first"); bnL=pick(bn,"latest"); bnF=pick(bn,"first")
def pair(enp,bnx):
    m=enp.merge(bnx,on=["task","part0"] if "part0" in enp else ["task","part"],suffixes=("_EN","_BN"))
    return m
enp=enp.assign(part0=enp.part.str.replace("_rerun","")); bnL=bnL.assign(part0=bnL.part.str.replace("_rerun","")); bnF=bnF.assign(part0=bnF.part.str.replace("_rerun",""))
def mk(bnx):
    m=enp.merge(bnx,on=["task","part0"],suffixes=("_EN","_BN"))
    m["outcome"]=[{"11":"PP","10":"PF","01":"FP","00":"FF"}[f"{a}{b}"] for a,b in zip(m.full_EN,m.full_BN)]
    return m
PL=mk(bnL); PF_=mk(bnF)
def summ(m,tag):
    e=m.full_EN.to_numpy().astype(bool); b=m.full_BN.to_numpy().astype(bool); n=len(m)
    pf=int((e&~b).sum()); fp=int((~e&b).sum()); pp=int((e&b).sum()); ff=int((~e&~b).sum())
    er,br=e.mean(),b.mean(); melr=(er-br)/er if er else np.nan
    p=binomtest(pf,pf+fp,.5).pvalue if pf+fp else 1.0
    ms=[]; gs=[]
    for _ in range(5000):
        i=rng.integers(0,n,n); ee=e[i].mean(); gs.append(ee-b[i].mean())
        if ee: ms.append((ee-b[i].mean())/ee)
    # partial credit
    fe=m.frac_EN.to_numpy(); fb=m.frac_BN.to_numpy()
    try: wp=wilcoxon(fe,fb).pvalue
    except Exception: wp=np.nan
    return dict(variant=tag,n_pairs=n,EN_full=int(e.sum()),BN_full=int(b.sum()),EN_rate=er,BN_rate=br,gap_pp=100*(er-br),
        gap_lo=100*np.percentile(gs,2.5),gap_hi=100*np.percentile(gs,97.5),MELR=melr,MELR_lo=np.percentile(ms,2.5),MELR_hi=np.percentile(ms,97.5),
        PP=pp,PF=pf,FP=fp,FF=ff,McNemar_exact_p=p,mean_score_EN=fe.mean(),mean_score_BN=fb.mean(),partial_gap_pp=100*(fe.mean()-fb.mean()),wilcoxon_p=wp)
S=[]
for m,tag in [(PL,"BN=latest run"),(PF_,"BN=first run")]:
    # collapse duplicate tasks (sde-install-go/openjdk in both sets): keep one per task using set order set1
    S.append(summ(m,tag+" | all task-runs"))
    S.append(summ(m.drop_duplicates("task",keep="first"),tag+" | unique tasks (set1 copy of duplicates)"))
    S.append(summ(m.drop_duplicates("task",keep="last"),tag+" | unique tasks (set2 copy of duplicates)"))
    for p0 in ["set1","set2"]: S.append(summ(m[m.part0==p0],tag+f" | {p0} ({SETS[p0]})"))
S=pd.DataFrame(S)
# checkpoint-level (descriptive; clustered by task)
ck=[]
for r in PL.itertuples():
    for i,(a,b) in enumerate(zip(r.ckpt_pass_EN,r.ckpt_pass_BN)):
        ck.append(dict(task=r.task,part=r.part0,ckpt=i+1,pts=r.ckpt_pts_EN[i][1],EN=a,BN=b))
ck=pd.DataFrame(ck); 
pf=int(((ck.EN==1)&(ck.BN==0)).sum()); fp=int(((ck.EN==0)&(ck.BN==1)).sum()); pp=int(((ck.EN==1)&(ck.BN==1)).sum()); ff=int(((ck.EN==0)&(ck.BN==0)).sum())
ckres=dict(n_ckpt=len(ck),EN=int(ck.EN.sum()),BN=int(ck.BN.sum()),PP=pp,PF=pf,FP=fp,FF=ff,McNemar_p=binomtest(pf,pf+fp,.5).pvalue if pf+fp else 1.0)
# run-to-run noise: BN repeats of same task/part, and install-go/openjdk across sets
rep=[]
for t,g in d[d.lang=="BN"].groupby("task"):
    if len(g)>1: rep.append(dict(task=t,lang="BN",runs=[(r.run_dir,r.score,r.total) for r in g.itertuples()],full_flags=list(g.full),disagree=g.full.nunique()>1))
for t,g in d[d.lang=="EN"].groupby("task"):
    if len(g)>1: rep.append(dict(task=t,lang="EN",runs=[(r.run_dir,r.score,r.total) for r in g.itertuples()],full_flags=list(g.full),disagree=g.full.nunique()>1))
rep=pd.DataFrame(rep)
# unpaired
unp=sorted(set(en.task)-set(bn.task)); onlybn=sorted(set(bn.task)-set(en.task))
cols=["task","part0","score_EN","total_EN","score_BN","total_BN","full_EN","full_BN","outcome","events_EN","events_BN","run_dir_BN"]
with pd.ExcelWriter(f"{O}/tac_stats.xlsx") as x:
    S.to_excel(x,sheet_name="summary",index=False)
    PL[cols].to_excel(x,sheet_name="paired_BN_latest",index=False)
    PF_[cols].to_excel(x,sheet_name="paired_BN_first",index=False)
    ck.to_excel(x,sheet_name="checkpoint_level",index=False)
    rep.to_excel(x,sheet_name="repeat_runs_noise",index=False)
PL.to_pickle(f"{O}/tac_paired_latest.pkl"); PF_.to_pickle(f"{O}/tac_paired_first.pkl")
pd.set_option("display.width",250,"display.max_columns",40,"display.max_colwidth",60)
print(S.round(3).T.to_string()); print(PL[cols].to_string()); print(ckres); print(rep.to_string()); print("EN-only",unp,"BN-only",onlybn)
