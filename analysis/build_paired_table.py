import json, os, glob, re
from collections import defaultdict
import pandas as pd

ROOT = r"."
EN_SIM = f"{ROOT}/tau2-bench/data/simulations"
BN_SIM = f"{ROOT}/tau2-bench-bn/data/simulations"

# (model label, EN prefix, BN prefix)
MODELS = [("gemma4-31b", "en", "bn"), ("gpt-oss", "oss_en", "oss_bn")]
DOMAINS = ["airline", "retail", "telecom", "banking", "mock"]

def load(sim_root, run):
    p = f"{sim_root}/{run}/results.json"
    if not os.path.exists(p):
        return None
    d = json.load(open(p, encoding="utf8"))
    out = {}
    for s in d["simulations"]:
        ri = s.get("reward_info") or {}
        out[(str(s["task_id"]), s.get("trial", 0))] = dict(
            reward=ri.get("reward"), term=s.get("termination_reason"),
            steps=len(s.get("messages", [])), idx=None, trial=s.get("trial", 0))
    return out

def task_info(sim_root, run):
    d = json.load(open(f"{sim_root}/{run}/results.json", encoding="utf8"))
    out = {}
    for t in d["tasks"]:
        ins = (t.get("user_scenario") or {}).get("instructions")
        if isinstance(ins, dict):
            rfc = (ins.get("reason_for_call") or "").strip()
            known = (ins.get("known_info") or "").strip()
            txt = rfc
        else:
            rfc, known, txt = "", "", (ins or "").strip()
        purpose = ((t.get("description") or {}).get("purpose") or "")
        out[str(t["id"])] = dict(purpose=purpose, text=txt, known=known)
    return out

def trace_path(sim_root, run, task_id, trial):
    res = {}
    d = f"{sim_root}/{run}/traces"
    if not os.path.isdir(d):
        return ""
    # trace files are named trace_<index>_t<trial>.txt; map via results order
    return d

rows = []
for model, enp, bnp in MODELS:
    for dom in DOMAINS:
        for part in ["100", "inc", "add"]:
            en_run = f"{enp}{part}_{dom}" if part == "100" else f"{enp}_{part}_{dom}"
            bn_run = f"{bnp}{part}_{dom}" if part == "100" else f"{bnp}_{part}_{dom}"
            en = load(EN_SIM, en_run); bn = load(BN_SIM, bn_run)
            if en is None or bn is None:
                if en is not None or bn is not None:
                    print("UNPAIRED run", model, en_run, bn_run, en is not None, bn is not None)
                continue
            # trace index = position in results.json simulations order
            def idx_map(sim_root, run):
                d = json.load(open(f"{sim_root}/{run}/results.json", encoding="utf8"))
                return {(str(s["task_id"]), s.get("trial", 0)): i for i, s in enumerate(d["simulations"])}
            em, bm = idx_map(EN_SIM, en_run), idx_map(BN_SIM, bn_run)
            eti, bti = task_info(EN_SIM, en_run), task_info(BN_SIM, bn_run)
            for k in sorted(set(en) | set(bn), key=lambda x: (len(x[0]), x[0], x[1])):
                e, b = en.get(k), bn.get(k)
                def lab(x):
                    if x is None: return ""
                    if "error" in str(x["term"]).lower() or x["reward"] is None: return "ERROR"
                    return "PASS" if x["reward"] >= 1.0 else "FAIL"
                def isErr(x):
                    return x is not None and ("error" in str(x["term"]).lower())
                el, bl = lab(e), lab(b)
                if "ERROR" in (el, bl):
                    cat = "EXCLUDED (infra error)"
                elif el and bl:
                    cat = {"PASSPASS": "EN-pass/BN-pass", "PASSFAIL": "EN-pass/BN-fail",
                           "FAILPASS": "EN-fail/BN-pass", "FAILFAIL": "EN-fail/BN-fail"}[el + bl]
                else:
                    cat = "UNPAIRED (missing in one language)"
                etp = f"{EN_SIM}/{en_run}/traces/trace_{em[k]}_t{k[1]}.txt" if e else ""
                btp = f"{BN_SIM}/{bn_run}/traces/trace_{bm[k]}_t{k[1]}.txt" if b else ""
                ti, bt = eti.get(k[0], {}), bti.get(k[0], {})
                tid = k[0]
                name = ti.get("purpose") or ""
                if dom == "telecom":
                    m = re.match(r"\[(.*?)\](.*?)\[PERSONA:(.*?)\]", tid)
                    name = f"{m.group(1)} | {m.group(2)} | persona={m.group(3)}" if m else tid
                elif not name or name.startswith("Task: "):
                    name = (ti.get("text") or "")[:90].replace(chr(10), " ")
                rows.append(dict(
                    Benchmark="tau2-bench (v1.0.1)", Domain=dom, Model=model, Part=part,
                    Benchmark_Task_ID=tid, Task_Name=name,
                    Task_Description_EN=(ti.get("text") or "")[:600],
                    Task_Description_BN=(bt.get("text") or "")[:600],
                    TaskID=k[0], Trial=k[1],
                    EN_Result=el, BN_Result=bl, Paired_Outcome=cat,
                    EN_Reward=e["reward"] if e else None, BN_Reward=b["reward"] if b else None,
                    EN_Termination=e["term"] if e else "", BN_Termination=b["term"] if b else "",
                    Infra_Error=("EN" if isErr(e) else "") + ("BN" if isErr(b) else ""),
                    EN_Steps=e["steps"] if e else None, BN_Steps=b["steps"] if b else None,
                    EN_Run=en_run, BN_Run=bn_run, EN_Trace=etp, BN_Trace=btp,
                    EN_Results_JSON=f"{EN_SIM}/{en_run}/results.json",
                    BN_Results_JSON=f"{BN_SIM}/{bn_run}/results.json",
                    Failure_Type="", First_Failure_Point="", Confound="", Root_Cause_Note=""))
df = pd.DataFrame(rows)
df["Repeat_Task_Across_Parts"] = df.duplicated(["Domain","Model","TaskID","Trial"], keep=False).map({True:"YES",False:""})
print(df.groupby(["Domain", "Model", "Paired_Outcome"]).size().unstack(fill_value=0))
print("dups", df.duplicated(["Domain","Model","TaskID","Trial"]).sum())
out = f"{ROOT}/analysis/paired_table_by_domain.xlsx"
with pd.ExcelWriter(out, engine="openpyxl") as w:
    summ = (df.groupby(["Domain", "Model", "Paired_Outcome"]).size().unstack(fill_value=0).reset_index())
    summ.to_excel(w, sheet_name="Summary", index=False)
    for dom in DOMAINS:
        sub = df[df.Domain == dom]
        if len(sub):
            sub.to_excel(w, sheet_name=dom, index=False)
    for ws in w.book.worksheets:
        ws.freeze_panes = "A2"
        for col in ws.columns:
            ws.column_dimensions[col[0].column_letter].width = min(40, max(10, len(str(col[0].value)) + 2))
        ws.auto_filter.ref = ws.dimensions
print("saved", out)
df.to_pickle("df.pkl")
