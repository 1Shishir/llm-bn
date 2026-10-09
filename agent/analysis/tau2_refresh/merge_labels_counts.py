import json, pandas as pd
R="."; O=f"{R}/agent/analysis/tau2_refresh"
FFP={"Instruction understanding","Entity or slot grounding","Task constraint preservation","Planning","Tool selection","Tool-argument construction","Tool execution","Result verification","Premature termination","Final response only","Unclear"}
FT={"Understanding failure","Planning failure","Wrong tool/action","Wrong tool argument","Execution/environment failure","Verification failure","Premature abandonment","Dialogue-state failure","Unclear"}
CF={"Genuine Bangla-related agent failure","Bangla user-simulator error","Translation/localization error","Tool/environment failure","Benchmark/task ambiguity","General model weakness (not Bangla-specific)","Unclear"}
new=pd.DataFrame(json.load(open(f"{O}/labels_new_A.json",encoding="utf8"))+json.load(open(f"{O}/labels_new_B.json",encoding="utf8")))
bad=[(r.case,c,getattr(r,c)) for r in new.itertuples() for c,S in(("first_failure_point",FFP),("failure_type",FT),("confound",CF)) if getattr(r,c) not in S]
print("invalid:",bad, "n new",len(new))
old=pd.read_excel(f"{R}/agent/analysis/inputs/step4_all_trace_notes.xlsx"); old["task_id"]=old.task_id.astype(str)
w=pd.read_pickle(f"{O}/paired_current.pkl")
cur=set(zip(w[w.outcome=="PF"].domain,w[w.outcome=="PF"].task_id,w[w.outcome=="PF"].model))
old=old[[ (d,t,m) in cur for d,t,m in zip(old.domain,old.task_id,old.model)]].assign(source="step4 (earlier)")
new=new.assign(source="refresh (new)",task_id=new.task_id.astype(str))
cols=["domain","task_id","model","first_failure_point","failure_type","confound","confidence","what_happened_en","what_happened_bn","divergence_point","missing_or_wrong_action","evidence","source"]
allc=pd.concat([old[cols],new[cols]],ignore_index=True); allc["first_failure_point"]=allc.first_failure_point.replace("Entity/slot grounding","Entity or slot grounding")
allc.to_excel(f"{O}/tau2_refresh_trace_notes_all.xlsx",index=False)
allc.to_csv(f"{O}/tau2_refresh_trace_notes_all.csv",index=False,encoding="utf-8-sig")
out={}
def dist(df,c): return df[c].value_counts()
with pd.ExcelWriter(f"{O}/tau2_refresh_counts.xlsx") as x:
    for name,df in [("ALL",allc),("gemma",allc[allc.model=="gemma"]),("oss",allc[allc.model=="oss"])]:
        for c in ["failure_type","first_failure_point","confound","domain"]:
            t=dist(df,c).rename("n").to_frame(); t["pct"]=(100*t.n/len(df)).round(1); t.to_excel(x,sheet_name=f"{name}_{c}"[:31])
        print(name,len(df)); 
        for c in ["failure_type","first_failure_point","confound"]: print(dist(df,c).to_string()); print()
    pd.crosstab(allc.domain,allc.confound).to_excel(x,sheet_name="domain_x_confound")
    pd.crosstab(allc.model,allc.confound).to_excel(x,sheet_name="model_x_confound")
print(pd.crosstab(allc.domain,allc.confound)); print(pd.crosstab(allc.model,allc.confound))
