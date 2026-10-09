import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, numpy as np
plt.rcParams.update({"font.family":"serif","font.size":8,"axes.spines.top":False,"axes.spines.right":False,"pdf.fonttype":42})
# ---- Fig 1: EN-BN gap with 95% CI
rows=[("τ²-bench, gemma4 (n=149)",13.4,4.7,22.1,"*"),("τ²-bench, gpt-oss (n=149)",-0.7,-10.1,8.7,""),
      ("OfficeBench, gemma4 (n=300)",8.0,3.0,13.0,"*"),("WorkBench, gemma4 (n=90)",-1.1,-10.0,7.8,""),
      ("WorkBench, gpt-oss (n=90)",5.6,-5.6,16.7,""),("TheAgentCompany, gemma4 (n=23)",13.0,0.0,26.1,"")]
fig,ax=plt.subplots(figsize=(3.2,2.0))
y=np.arange(len(rows))[::-1]
for yi,(l,g,lo,hi,s) in zip(y,rows):
    c="#1f4e79" if s else "#8a8a8a"
    ax.plot([lo,hi],[yi,yi],color=c,lw=1.4); ax.plot(g,yi,"o",color=c,ms=4)
    ax.text(hi+0.8,yi,s,va="center",fontsize=9,color=c)
ax.axvline(0,color="k",lw=0.6,ls="--"); ax.set_yticks(y); ax.set_yticklabels([r[0] for r in rows])
ax.set_xlabel("EN − BN gap (pp)"); plt.tight_layout(); plt.savefig("figs/fig_gap.pdf",bbox_inches="tight"); plt.close()
# ---- Fig 2: attribution of EN-pass/BN-fail cases
comp=["Translation","User/NPC simulator","Checker","Harness/tool","Agent (both langs)","Agent (Bangla-specific)","Unclear/noise"]
col=["#c6dbef","#6baed6","#2171b5","#08306b","#fdae6b","#e6550d","#bdbdbd"]
data={"τ²-bench (66)":[0,35,1,0,21,8,1],"OfficeBench (42)":[6,0,15,5,3,6,7],"WorkBench (22)":[1,0,1,0,17,3,0],"TheAgentCo. (3)":[0,0,1,0,0,0,2]}
fig,ax=plt.subplots(figsize=(3.2,2.5)); names=list(data)[::-1]
for i,n in enumerate(names):
    v=np.array(data[n]); p=100*v/v.sum(); left=0
    for j,x in enumerate(p):
        ax.barh(i,x,left=left,color=col[j],edgecolor="white",lw=0.4,label=comp[j] if i==0 else None); left+=x
ax.set_yticks(range(len(names))); ax.set_yticklabels(names); ax.set_xlim(0,100); ax.set_xlabel("% of EN-pass/BN-fail cases")
ax.legend(ncol=2,fontsize=5.6,loc="lower center",bbox_to_anchor=(0.35,1.0),frameon=False)
plt.tight_layout(); plt.savefig("figs/fig_attribution.pdf",bbox_inches="tight"); plt.close()
# ---- Fig 3: gap before/after correcting the instrument
rows=[("τ² gemma: drop premature ends (sym.)",11.5,7.1),("OfficeBench: credit Bangla-script answers",8.0,3.0),
      ("OfficeBench: drop artifacts (sym.)",8.0,1.9),("τ² gpt-oss: drop sim. cases (one-sided)",-0.7,-12.8)]
fig,ax=plt.subplots(figsize=(3.3,1.7)); y=np.arange(len(rows))[::-1]
for yi,(l,a,b) in zip(y,rows):
    c="#b2182b" if "one-sided" in l else "#1f4e79"
    ax.annotate("",xy=(b,yi),xytext=(a,yi),arrowprops=dict(arrowstyle="->",color=c,lw=1.2))
    ax.plot(a,yi,"o",color="#8a8a8a",ms=3.5)
ax.axvline(0,color="k",lw=0.6,ls="--"); ax.set_yticks(y); ax.set_yticklabels([r[0] for r in rows],fontsize=6.6)
ax.set_xlabel("EN − BN gap (pp)"); ax.set_xlim(-15,14)
plt.tight_layout(); plt.savefig("figs/fig_correction.pdf",bbox_inches="tight"); plt.close()
print("figs done")
