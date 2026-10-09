"""Rebuild the tau2 paired EN/BN table from ALL current run dirs (incl. fix / gap reruns).
Rule per (model, lang, domain, task): prefer a non-error result; among non-error take the latest run.
Excludes smoke runs, timestamp-named early runs, and s3_* (2nd EN trial, no BN pair)."""
import json, glob, os, re, pandas as pd
R = "."
OUT = f"{R}/agent/analysis/tau2_refresh"
DOM = {"banking_knowledge": "banking"}
rows = []
for root in ("benchmarks/tau2-bench", "benchmarks/tau2-bench-bn"):
    for p in glob.glob(f"{R}/{root}/data/simulations/*/results.json"):
        run = os.path.basename(os.path.dirname(p))
        if run.startswith(("smoke", "bn_smoke", "s3_", "2026")): continue
        j = json.load(open(p, encoding="utf8")); info = j["info"]
        agent = (info.get("agent_info") or {}).get("llm", "")
        model = "gemma" if "gemma" in agent else "oss" if "gpt-oss" in agent else None
        if not model: continue
        dom = info["environment_info"]["domain_name"]; dom = DOM.get(dom, dom)
        lang = "BN" if re.search(r"(^|_)bn", run) else "EN"
        mt = os.path.getmtime(p)
        for i, s in enumerate(j["simulations"]):
            ri = s.get("reward_info") or {}; term = str(s.get("termination_reason"))
            err = "error" in term.lower() or ri.get("reward") is None
            rows.append(dict(model=model, lang=lang, domain=dom, task_id=str(s["task_id"]), run=run, root=root,
                             idx=i, reward=ri.get("reward"), term=term, err=err, steps=len(s.get("messages", [])),
                             mtime=mt, start=s.get("start_time") or ""))
a = pd.DataFrame(rows)
a.to_pickle(f"{OUT}/all_sims.pkl")
# choose one result per key
a = a.sort_values(["err", "start"], ascending=[True, False])
best = a.drop_duplicates(["model", "lang", "domain", "task_id"], keep="first")
w = best.pivot_table(index=["domain", "task_id", "model"], columns="lang",
                     values=["reward", "err", "steps"], aggfunc="first")
w.columns = [f"{x}_{y}" for x, y in w.columns]; w = w.reset_index()
runs = best.pivot_table(index=["domain", "task_id", "model"], columns="lang", values="run", aggfunc="first")
runs.columns = [f"run_{c}" for c in runs.columns]; w = w.merge(runs.reset_index(), on=["domain", "task_id", "model"])
def lab(r, e):
    if pd.isna(e): return ""
    if e or pd.isna(r): return "ERROR"
    return "PASS" if r >= 1 else "FAIL"
w["EN"] = [lab(r, e) for r, e in zip(w.get("reward_EN"), w.get("err_EN"))]
w["BN"] = [lab(r, e) for r, e in zip(w.get("reward_BN"), w.get("err_BN"))]
def cat(e, b):
    if "" in (e, b): return "UNPAIRED"
    if "ERROR" in (e, b): return "EXCLUDED"
    return {"PASSPASS": "PP", "PASSFAIL": "PF", "FAILPASS": "FP", "FAILFAIL": "FF"}[e + b]
w["outcome"] = [cat(e, b) for e, b in zip(w.EN, w.BN)]
w.to_pickle(f"{OUT}/paired_current.pkl"); w.to_csv(f"{OUT}/paired_current.csv", index=False, encoding="utf-8-sig")
print(w.groupby(["model", "domain", "outcome"]).size().unstack(fill_value=0))
