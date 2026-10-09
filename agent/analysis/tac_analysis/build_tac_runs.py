"""Collect every benchmarks/TheAgentCompany run (gemma4:31b) into one table; EN vs BN paired per task."""
import json, glob, os, re, pandas as pd
R="."; EV=f"{R}/benchmarks/TheAgentCompany/evaluation"; O=f"{R}/agent/analysis/tac_analysis"
RUNS=[("outputs","EN","set1"),("outputs_bn","BN","set1"),("outputs_rc_bn_full","BN","set1_rerun"),
      ("outputs_set2","EN","set2"),("outputs_set2_bn","BN","set2"),("outputs_set2_bn_full","BN","set2_rerun")]
rows=[]
for d,lang,part in RUNS:
    for f in sorted(glob.glob(f"{EV}/{d}/eval_*.json")):
        t=re.sub(r"^eval_|-image\.json$","",os.path.basename(f)); j=json.load(open(f,encoding="utf8"))
        ck=j["checkpoints"]; fs=j["final_score"]
        traj=f"{EV}/{d}/traj_{t}-image.json"; n=len(json.load(open(traj,encoding="utf8"))) if os.path.exists(traj) else None
        rows.append(dict(run_dir=d,lang=lang,part=part,task=t,score=fs["result"],total=fs["total"],frac=fs["result"]/fs["total"],
            full=int(fs["result"]==fs["total"]),n_ckpt=len(ck),ckpt_pass=[int(c["result"]==c["total"]) for c in ck],
            ckpt_pts=[(int(c["result"]),c["total"]) for c in ck],events=n,traj=traj,
            trace=f"{EV}/{d}/trace_{t}-image.txt" if os.path.exists(f"{EV}/{d}/trace_{t}-image.txt") else ""))
df=pd.DataFrame(rows); df.to_pickle(f"{O}/tac_runs.pkl")
df.drop(columns=["traj"]).to_csv(f"{O}/tac_runs_all.csv",index=False,encoding="utf-8-sig")
print(df.groupby(["run_dir","lang"]).size())
