import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams.update({"font.family":"serif","font.serif":["Times New Roman","DejaVu Serif"],"font.size":10,"pdf.fonttype":42})
EN,BN="#1F77D0","#E8552B"
fig,ax=plt.subplots(1,3,figsize=(11.5,3.5),gridspec_kw={"width_ratios":[1,1.15,1.25]})

# (a) success rates
a=ax[0]
for i,(m,e,b) in enumerate([("gemma4-31b",55.4,41.5),("gpt-oss",36.9,38.5)]):
    a.bar(i-0.19,e,0.36,color=EN,label="EN" if i==0 else None)
    a.bar(i+0.19,b,0.36,color=BN,label="BN" if i==0 else None)
    a.text(i-0.19,e+1.2,f"{e}",ha="center",fontsize=9); a.text(i+0.19,b+1.2,f"{b}",ha="center",fontsize=9)
a.text(0,66,"MELR 25.0%\np = 0.006",ha="center",fontsize=9)
a.text(1,50,"MELR $-$4.2%\np = 0.871",ha="center",fontsize=9)
a.set_xticks([0,1]); a.set_xticklabels(["gemma4-31b","gpt-oss"]); a.set_ylim(0,80)
a.set_ylabel("Task success (%)"); a.legend(frameon=False,loc="upper right",ncol=2,bbox_to_anchor=(1,1.02))
a.set_title("(a) The gap is model-dependent",fontsize=10.5)

# (b) confounds of 47 EN-pass/BN-fail pairs
b=ax[1]
labs=["User-simulator error","General model weakness","Genuine Bangla agent failure","Translation / task ambiguity"]
vals=[25,17,3,2]; cols=["#8C8C8C","#B9B9B9","#B5473A","#D9D9D9"]
y=range(len(vals))[::-1]
b.barh(list(y),vals,color=cols,edgecolor="none")
for yi,v in zip(y,vals): b.text(v+0.5,yi,f"{v} ({v/47:.0%})",va="center",fontsize=9)
b.set_yticks(list(y)); b.set_yticklabels(labs); b.set_xlim(0,34)
b.set_xlabel("EN-pass / BN-fail pairs (n = 47)")
b.set_title("(b) Most of the raw gap is not Bangla itself",fontsize=10.5)
for s in ("top","right"): b.spines[s].set_visible(False)

# (c) shared failure types EN vs BN
c=ax[2]
items=[("Auth. lookup fails\n(runs, per 100)",4/68*100,18/65*100),
       ("Wrong write-tool\narguments (count)",72,103),
       ("Premature STOP\nbefore write (runs)",30,41)]
import numpy as np
x=np.arange(len(items))
for i,(l,e,bb) in enumerate(items):
    c.bar(i-0.19,e,0.36,color=EN); c.bar(i+0.19,bb,0.36,color=BN)
    c.text(i-0.19,e+2,f"{e:.0f}",ha="center",fontsize=9); c.text(i+0.19,bb+2,f"{bb:.0f}",ha="center",fontsize=9)
c.set_xticks(x); c.set_xticklabels([t[0] for t in items],fontsize=8.5); c.set_ylim(0,125)
c.set_title("(c) Same failure types in both models (pooled)",fontsize=10.5)
for s in ("top","right"): c.spines[s].set_visible(False)
a.spines["top"].set_visible(False); a.spines["right"].set_visible(False)
fig.tight_layout()
fig.savefig("fig2_findings.pdf"); fig.savefig("fig2_findings.png",dpi=150)
