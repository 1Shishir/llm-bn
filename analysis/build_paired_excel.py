"""Build the paired EN-vs-BN task table (one row per benchmark task, models side by side).

Usage (run from the tau2-bench folder that contains data/simulations):
    python build_paired_excel.py                       # teammate defaults: tm_en_* / tm_bn_*
    python build_paired_excel.py --sim data/simulations --out paired_table_teammate.xlsx
Custom pairs:  --pair retail,tm_en_retail,tm_bn_retail,gemma,tm   (domain,en_run,bn_run,model_tag,part)
"""
import argparse, json, os, re
import pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("--sim", default="data/simulations")
ap.add_argument("--bn-sim", default=None, help="BN sim root if different from --sim")
ap.add_argument("--out", default="paired_table_teammate.xlsx")
ap.add_argument("--source", default="teammate")
ap.add_argument("--pair", action="append", default=[])
a = ap.parse_args()
BN_SIM = a.bn_sim or a.sim

pairs = [tuple(p.split(",")) for p in a.pair] or [
    ("retail", "tm_en_retail", "tm_bn_retail", "gemma", "tm"),
    ("banking", "tm_en_banking", "tm_bn_banking", "gemma", "tm"),
    ("telecom", "tm_en_telecom", "tm_bn_telecom", "gemma", "tm"),
]
MODEL_LABEL = {"gemma": "gemma4-31b", "oss": "gpt-oss"}
TAGS = ["gemma", "oss"]
DOMAINS = ["airline", "retail", "telecom", "banking", "mock"]
PART_RANK = {"100": 0, "tm": 0, "inc": 1, "add": 2}


def safe(tid):
    return "".join(ch if ch not in '<>:"/\\|?*[]' else "_" for ch in str(tid))[:120]


def load(root, run):
    p = os.path.join(root, run, "results.json")
    if not os.path.exists(p):
        print("!! missing", p)
        return None
    d = json.load(open(p, encoding="utf8"))
    tasks = {}
    for t in d["tasks"]:
        ins = (t.get("user_scenario") or {}).get("instructions")
        text = (ins.get("reason_for_call") or "").strip() if isinstance(ins, dict) else (ins or "").strip()
        tasks[str(t["id"])] = dict(purpose=((t.get("description") or {}).get("purpose") or ""), text=text)
    sims = {}
    for s in d["simulations"]:
        ri = s.get("reward_info") or {}
        term = str(s.get("termination_reason"))
        r = ri.get("reward")
        res = "ERROR" if ("error" in term.lower() or r is None) else ("PASS" if r >= 1.0 else "FAIL")
        tid, trial = str(s["task_id"]), s.get("trial", 0)
        tp = os.path.join(root, run, "traces", f"trace_{safe(tid)}_t{trial}.txt").replace("\\", "/")
        sims[(tid, trial)] = dict(res=res, term=term, steps=len(s.get("messages", [])),
                                  trace=tp if os.path.exists(tp) else "NOT FOUND: " + tp)
    return tasks, sims


def task_name(dom, tid, ti):
    name = ti.get("purpose") or ""
    if dom == "telecom":
        m = re.match(r"\[(.*?)\](.*?)\[PERSONA:(.*?)\]", tid)
        return f"{m.group(1)} | {m.group(2)} | persona={m.group(3)}" if m else tid
    if not name or name.startswith("Task: "):
        name = (ti.get("text") or "")[:90].replace(chr(10), " ")
    return name


rows = []
for dom, en_run, bn_run, tag, part in pairs:
    E, B = load(a.sim, en_run), load(BN_SIM, bn_run)
    if not E or not B:
        continue
    for k in sorted(set(E[1]) | set(B[1]), key=lambda x: (len(x[0]), x[0], x[1])):
        e, b = E[1].get(k), B[1].get(k)
        el, bl = (e or {}).get("res", ""), (b or {}).get("res", "")
        if "ERROR" in (el, bl):
            cat = "EXCLUDED (infra error)"
        elif el and bl:
            cat = {"PASSPASS": "EN-pass/BN-pass", "PASSFAIL": "EN-pass/BN-fail",
                   "FAILPASS": "EN-fail/BN-pass", "FAILFAIL": "EN-fail/BN-fail"}[el + bl]
        else:
            cat = "UNPAIRED (missing in one language)"
        ti, bt = E[0].get(k[0], {}), B[0].get(k[0], {})
        rows.append(dict(Domain=dom, Part=part, Tag=tag, TaskID=k[0], Name=task_name(dom, k[0], ti),
                         DescEN=(ti.get("text") or "")[:600], DescBN=(bt.get("text") or "")[:600],
                         EN=el, BN=bl, Outcome=cat, ENT=(e or {}).get("term", ""), BNT=(b or {}).get("term", ""),
                         ENS=(e or {}).get("steps"), BNS=(b or {}).get("steps"),
                         ENP=(e or {}).get("trace", ""), BNP=(b or {}).get("trace", "")))
df = pd.DataFrame(rows)
df["rank"] = df.Part.map(PART_RANK).fillna(9)
df = df.sort_values(["Domain", "Tag", "TaskID", "rank"])
first = df.drop_duplicates(["Domain", "Tag", "TaskID"], keep="first")
extra = df[df.duplicated(["Domain", "Tag", "TaskID"], keep="first")]

out = {}
for dom in DOMAINS:
    f = first[first.Domain == dom]
    if f.empty:
        continue
    b = (f.sort_values("rank").drop_duplicates("TaskID")
         [["Domain", "TaskID", "Name", "DescEN", "DescBN", "Part"]].reset_index(drop=True))
    b.insert(0, "Benchmark", "tau2-bench (v1.0.1)")
    b.columns = ["Benchmark", "Domain", "Benchmark_Task_ID", "Task_Name", "Task_Description_EN",
                 "Task_Description_BN", "Part"]
    for tag in TAGS:
        m = f[f.Tag == tag].set_index("TaskID")
        ren = {"EN": f"{tag}_EN", "BN": f"{tag}_BN", "Outcome": f"{tag}_Outcome", "ENT": f"{tag}_EN_Term",
               "BNT": f"{tag}_BN_Term", "ENS": f"{tag}_EN_Steps", "BNS": f"{tag}_BN_Steps",
               "ENP": f"{tag}_EN_Trace", "BNP": f"{tag}_BN_Trace"}
        if m.empty:
            for c in ren.values():
                b[c] = ""
            b[f"{tag}_Outcome"] = "not run"
        else:
            b = b.merge(m[list(ren)].rename(columns=ren), left_on="Benchmark_Task_ID", right_index=True, how="left")
            b[f"{tag}_Outcome"] = b[f"{tag}_Outcome"].fillna("not run")
    notes = []
    for tid in b.Benchmark_Task_ID:
        e = extra[(extra.Domain == dom) & (extra.TaskID == tid)]
        notes.append("; ".join(f"{MODEL_LABEL[r.Tag]} rerun in part '{r.Part}': EN={r.EN} BN={r.BN}"
                               for r in e.itertuples()))
    b["Also_Run_In_Other_Part"] = notes
    for c in ["Failure_Type", "First_Failure_Point", "Confound", "Root_Cause_Note"]:
        b[c] = ""
    b["Source"] = a.source
    out[dom] = b

summ = []
for dom, b in out.items():
    for tag in TAGS:
        vc = b[f"{tag}_Outcome"].value_counts()
        summ.append(dict(Domain=dom, Model=MODEL_LABEL[tag], Unique_Tasks=len(b), **{k: int(vc.get(k, 0)) for k in
                    ["EN-pass/BN-pass", "EN-pass/BN-fail", "EN-fail/BN-pass", "EN-fail/BN-fail",
                     "EXCLUDED (infra error)", "not run"]}))
with pd.ExcelWriter(a.out, engine="openpyxl") as w:
    pd.DataFrame(summ).to_excel(w, sheet_name="Summary", index=False)
    for dom, b in out.items():
        b.to_excel(w, sheet_name=dom, index=False)
    for ws in w.book.worksheets:
        ws.freeze_panes = "E2" if ws.title != "Summary" else "A2"
        ws.auto_filter.ref = ws.dimensions
        for col in ws.columns:
            h = str(col[0].value)
            ws.column_dimensions[col[0].column_letter].width = 45 if h.startswith("Task_") else min(30, max(10, len(h) + 2))
print(pd.DataFrame(summ).to_string())
print("saved", a.out)
nf = sum(str(v).startswith("NOT FOUND") for b in out.values() for c in b.columns if c.endswith("_Trace") for v in b[c])
print("trace paths not found:", nf)
