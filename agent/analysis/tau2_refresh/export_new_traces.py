import json, os, sys
sys.path.insert(0,"./benchmarks/tau2-bench")
from make_traces import render_task
R="./agent/analysis/tau2_refresh"
os.makedirs(f"{R}/new_case_traces",exist_ok=True)
cases=json.load(open(f"{R}/new_cases_manifest.json",encoding="utf8"))
for c in cases:
    gt={}
    for L,rp,ix in (("EN",c["en_results"],c["en_idx"]),("BN",c["bn_results"],c["bn_idx"])):
        j=json.load(open(rp,encoding="utf8")); s=j["simulations"][ix]
        assert str(s["task_id"])==c["task_id"]
        txt=render_task(s)[0]
        open(f"{R}/new_case_traces/{c['case']}_{L}.txt","w",encoding="utf8").write(txt)
        t=[x for x in j["tasks"] if str(x["id"])==c["task_id"]][0]
        ri=s.get("reward_info") or {}
        gt[L]=dict(termination=s.get("termination_reason"),reward=ri.get("reward"),reward_breakdown=ri.get("reward_breakdown"),
            action_checks=ri.get("action_checks"),env_assertions=ri.get("env_assertions"),db_check=ri.get("db_check"),
            communicate_checks=ri.get("communicate_checks"),nl_assertions=ri.get("nl_assertions"))
        gt["evaluation_criteria_"+L]=t.get("evaluation_criteria")
        gt["instructions_"+L]=(t.get("user_scenario") or {}).get("instructions")
    json.dump(gt,open(f"{R}/new_case_traces/{c['case']}_ground_truth.json","w",encoding="utf8"),ensure_ascii=False,indent=1,default=str)
print("ok",len(cases)); print(open(f"{R}/new_case_traces/N01_BN.txt",encoding="utf8").read()[:600])
