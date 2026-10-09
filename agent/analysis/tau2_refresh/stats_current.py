"""Pipeline §2 + §11 on CURRENT tau2 data (primary runs incl. fix reruns + teammate gemma 250)."""
import numpy as np, pandas as pd, json
from scipy.stats import binomtest
def proportion_confint(k,n,method="wilson"):
    z=1.959964;ph=k/n;d=1+z*z/n;c=(ph+z*z/(2*n))/d;h=z*np.sqrt(ph*(1-ph)/n+z*z/(4*n*n))/d;return (c-h,c+h)
R="."; O=f"{R}/agent/analysis/tau2_refresh"
rng=np.random.default_rng(20261007)
w=pd.read_pickle(f"{O}/paired_current.pkl"); w=w[w.domain!="mock"]
w["source"]="primary"
pt=pd.read_excel(__import__("os").environ.get("TEAMMATE_XLSX","TAU2_Bangla_vs_English_Results.xlsx"),sheet_name="PerTask")  # teammate 250-task export; not in repo, set TEAMMATE_XLSX
def lab(r,t):
    if "error" in str(t).lower() or pd.isna(r): return "ERROR"
    return "PASS" if float(r)>=1 else "FAIL"
tm=pd.DataFrame(dict(domain=pt["Domain"],task_id=pt["Task ID"].astype(str),model="gemma",
    EN=[lab(r,t) for r,t in zip(pt["EN reward"],pt["EN termination"])],BN=[lab(r,t) for r,t in zip(pt["BN reward"],pt["BN termination"])],source="teammate"))
tm["outcome"]=[{"PASSPASS":"PP","PASSFAIL":"PF","FAILPASS":"FP","FAILFAIL":"FF"}.get(e+b,"EXCLUDED") for e,b in zip(tm.EN,tm.BN)]
full=pd.concat([w[["domain","task_id","model","EN","BN","outcome","source"]],tm],ignore_index=True)
full.to_pickle(f"{O}/full_current.pkl")
G=full[full.outcome.isin(["PP","PF","FP","FF"])]
def st(sub,B=5000):
    e=(sub.EN=="PASS").to_numpy(); b=(sub.BN=="PASS").to_numpy(); n=len(e)
    if n==0: return dict(n=0)
    pf=int((e&~b).sum()); fp=int((~e&b).sum()); pp=int((e&b).sum()); ff=int((~e&~b).sum())
    er,br=e.mean(),b.mean(); melr=(er-br)/er if er else np.nan
    p=binomtest(pf,pf+fp,.5).pvalue if pf+fp else 1.0
    gs=[];ms=[]
    for _ in range(B):
        i=rng.integers(0,n,n); ee=e[i].mean(); gs.append(ee-b[i].mean())
        if ee: ms.append((ee-b[i].mean())/ee)
    el=proportion_confint(e.sum(),n,method="wilson"); bl=proportion_confint(b.sum(),n,method="wilson")
    orr=(pf+.5)/(fp+.5); se=np.sqrt(1/(pf+.5)+1/(fp+.5))
    return dict(n=n,EN_pass=int(e.sum()),BN_pass=int(b.sum()),EN_rate=er,EN_lo=el[0],EN_hi=el[1],BN_rate=br,BN_lo=bl[0],BN_hi=bl[1],
        gap_pp=100*(er-br),gap_lo=100*np.percentile(gs,2.5),gap_hi=100*np.percentile(gs,97.5),
        MELR=melr,MELR_lo=np.percentile(ms,2.5) if ms else np.nan,MELR_hi=np.percentile(ms,97.5) if ms else np.nan,
        PP=pp,PF=pf,FP=fp,FF=ff,McNemar_p=p,cohens_g=(pf/(pf+fp)-.5) if pf+fp else 0,OR=orr,OR_lo=np.exp(np.log(orr)-1.96*se),OR_hi=np.exp(np.log(orr)+1.96*se))
def holm(ps):
    ps=np.array(ps);o=np.argsort(ps);m=len(ps);adj=np.empty(m);run=0
    for r,i in enumerate(o): run=max(run,(m-r)*ps[i]);adj[i]=min(1,run)
    return adj
# set definitions
prim=G[G.source=="primary"]
sets={}
# all-4 on primary
piv=prim.pivot_table(index=["domain","task_id"],columns="model",values=["EN","BN"],aggfunc="first")
ok=piv.dropna().index
all4=prim[[ (d,t) in set(ok) for d,t in zip(prim.domain,prim.task_id)]]
sets["A_gemma_all(primary+teammate)"]=G[G.model=="gemma"]
sets["B_gemma_primary"]=prim[prim.model=="gemma"]
sets["C_oss_all_gradeable"]=prim[prim.model=="oss"]
sets["D_all4_intersection_gemma"]=all4[all4.model=="gemma"]
sets["D_all4_intersection_oss"]=all4[all4.model=="oss"]
rows=[]
for name,df in sets.items():
    rows.append(dict(set=name,domain="ALL",**st(df)))
    for d in ["airline","retail","telecom","banking"]:
        s=st(df[df.domain==d])
        if s["n"]: rows.append(dict(set=name,domain=d,**s))
res=pd.DataFrame(rows)
# Holm within each set across domains
res["p_holm"]=np.nan
for name in sets:
    m=(res.set==name)&(res.domain!="ALL"); 
    if m.sum(): res.loc[m,"p_holm"]=holm(res.loc[m,"McNemar_p"].to_numpy())
# model gap difference on all4
def gd(df,B=5000):
    p=df.pivot_table(index=["domain","task_id"],columns="model",values=["EN","BN"],aggfunc="first")
    ge=(p[("EN","gemma")]=="PASS").to_numpy();gb=(p[("BN","gemma")]=="PASS").to_numpy();oe=(p[("EN","oss")]=="PASS").to_numpy();ob=(p[("BN","oss")]=="PASS").to_numpy();n=len(ge)
    obs=(ge.mean()-gb.mean())-(oe.mean()-ob.mean());bs=[]
    for _ in range(B):
        i=rng.integers(0,n,n);bs.append((ge[i].mean()-gb[i].mean())-(oe[i].mean()-ob[i].mean()))
    bs=np.array(bs);return dict(n=n,gemma_gap_minus_oss_gap_pp=100*obs,lo=100*np.percentile(bs,2.5),hi=100*np.percentile(bs,97.5),p=min(1,2*min((bs<=0).mean(),(bs>=0).mean())))
gdiff=pd.DataFrame([dict(subset="all-4 intersection",**gd(all4)),dict(subset="all-4 w/o telecom",**gd(all4[all4.domain!="telecom"]))])
# sensitivity: drop telecom, drop teammate
sens=[]
for nm,df in [("gemma all, w/o telecom",sets["A_gemma_all(primary+teammate)"].query("domain!='telecom'")),
              ("gemma primary only, w/o telecom",sets["B_gemma_primary"].query("domain!='telecom'")),
              ("oss w/o telecom",sets["C_oss_all_gradeable"].query("domain!='telecom'")),
              ("oss telecom only",sets["C_oss_all_gradeable"].query("domain=='telecom'")),
              ("gemma teammate only",G[G.source=="teammate"])]:
    sens.append(dict(analysis=nm,**st(df)))
sens=pd.DataFrame(sens)
# old-vs-new comparison (old = step1 130 set)
old=pd.read_excel(f"{R}/agent/analysis/inputs/step1_basic_metrics_130.xlsx")
with pd.ExcelWriter(f"{O}/tau2_refresh_stats.xlsx") as x:
    res.to_excel(x,sheet_name="main_stats",index=False);gdiff.to_excel(x,sheet_name="model_gap_diff",index=False);sens.to_excel(x,sheet_name="sensitivity",index=False);old.to_excel(x,sheet_name="OLD_130set_step1",index=False)
    full.groupby(["source","model","domain","outcome"]).size().unstack(fill_value=0).reset_index().to_excel(x,sheet_name="outcome_counts",index=False)
pd.set_option("display.width",260,"display.max_columns",40)
c=["set","domain","n","EN_rate","BN_rate","gap_pp","MELR","MELR_lo","MELR_hi","PP","PF","FP","FF","McNemar_p","p_holm"]
print(res[c].round(3).to_string(index=False));print(gdiff.round(3));print(sens[["analysis","n","EN_rate","BN_rate","gap_pp","MELR","PF","FP","McNemar_p"]].round(3))
