import json, re, pandas as pd
R = "."
D = f"{R}/tau2-bench/data/tau2/domains"
TM = r"<HOME>/Downloads\TAU2_Bangla_vs_English_Results.xlsx"
mine = pd.read_excel(f"{R}/analysis/paired_table_by_domain.xlsx", sheet_name=None, dtype=object)
pt = pd.read_excel(TM, sheet_name="PerTask", dtype=object)

def tasks(path):
    out = {}
    for t in json.load(open(path, encoding="utf8")):
        ins = (t.get("user_scenario") or {}).get("instructions")
        txt = (ins.get("reason_for_call") or "").strip() if isinstance(ins, dict) else (ins or "").strip()
        out[str(t["id"])] = dict(purpose=((t.get("description") or {}).get("purpose") or ""), text=txt)
    return out
SRC = {"retail": tasks(f"{D}/retail/tasks.ossrun.bak"), "banking": tasks(f"{D}/banking_knowledge/tasks.json"),
       "telecom": {}}
for f in ["tasks_full.json", "tasks.json", "tasks_inc.json", "tasks_add.json"]:
    try: SRC["telecom"].update(tasks(f"{D}/telecom/{f}"))
    except Exception as e: print("skip", f, e)

def name(dom, tid, ti):
    if dom == "telecom":
        m = re.match(r"\[(.*?)\](.*?)\[PERSONA:(.*?)\]", tid)
        return f"{m.group(1)} | {m.group(2)} | persona={m.group(3)}" if m else tid
    n = ti.get("purpose") or ""
    if not n or n.startswith("Task: "): n = (ti.get("text") or "")[:90].replace("\n", " ")
    return n

def lab(r, t):
    t = str(t)
    if "error" in t.lower() or pd.isna(r): return "ERROR"
    return "PASS" if float(r) >= 1.0 else "FAIL"

rows = []
for r in pt.itertuples(index=False):
    d = dict(zip(pt.columns, r)); dom = d["Domain"]; tid = str(d["Task ID"])
    ti = SRC[dom].get(tid, {})
    el, bl = lab(d["EN reward"], d["EN termination"]), lab(d["BN reward"], d["BN termination"])
    cat = ("EXCLUDED (infra error)" if "ERROR" in (el, bl) else
           {"PASSPASS": "EN-pass/BN-pass", "PASSFAIL": "EN-pass/BN-fail", "FAILPASS": "EN-fail/BN-pass", "FAILFAIL": "EN-fail/BN-fail"}[el + bl])
    rows.append(dict(Benchmark="tau2-bench (v1.0.1)", Domain=dom, Benchmark_Task_ID=tid, Task_Name=name(dom, tid, ti),
        Task_Description_EN=(ti.get("text") or "")[:600], Task_Description_BN="", Part="tm",
        gemma_EN=el, gemma_BN=bl, gemma_Outcome=cat, gemma_EN_Term=d["EN termination"], gemma_BN_Term=d["BN termination"],
        gemma_EN_Steps=d["EN msgs"], gemma_BN_Steps=d["BN msgs"], gemma_EN_Trace="", gemma_BN_Trace="",
        oss_EN="", oss_BN="", oss_Outcome="not run", oss_EN_Term="", oss_BN_Term="", oss_EN_Steps="", oss_BN_Steps="",
        oss_EN_Trace="", oss_BN_Trace="", Also_Run_In_Other_Part="", Failure_Type="", First_Failure_Point="", Confound="", Root_Cause_Note="", Source="teammate"))
tm = pd.DataFrame(rows)
missing = (tm.Task_Description_EN == "").groupby(tm.Domain).sum(); print("tasks without EN description:\n", missing)

OUT = f"{R}/analysis/paired_table_merged.xlsx"
MODEL = {"gemma": "gemma4-31b", "oss": "gpt-oss"}
out = {}
for dom in ["airline", "retail", "telecom", "banking", "mock"]:
    a = mine[dom]; a["Source"] = "primary"
    b = pd.concat([a, tm[tm.Domain == dom]], ignore_index=True)[list(a.columns)]
    assert not b.duplicated("Benchmark_Task_ID").any(), dom
    out[dom] = b
summ = []
for dom, b in out.items():
    for tag, m in MODEL.items():
        vc = b[f"{tag}_Outcome"].value_counts()
        summ.append(dict(Domain=dom, Model=m, Unique_Tasks=len(b), **{k: int(vc.get(k, 0)) for k in
            ["EN-pass/BN-pass", "EN-pass/BN-fail", "EN-fail/BN-pass", "EN-fail/BN-fail", "EXCLUDED (infra error)", "not run"]}))
with pd.ExcelWriter(OUT, engine="openpyxl") as w:
    pd.DataFrame(summ).to_excel(w, sheet_name="Summary", index=False)
    for dom, b in out.items(): b.to_excel(w, sheet_name=dom, index=False)
    for ws in w.book.worksheets:
        ws.freeze_panes = "E2" if ws.title != "Summary" else "A2"; ws.auto_filter.ref = ws.dimensions
        for col in ws.columns:
            h = str(col[0].value); ws.column_dimensions[col[0].column_letter].width = 45 if h.startswith("Task_") else min(30, max(10, len(h) + 2))
print(pd.DataFrame(summ).to_string()); print({d: len(b) for d, b in out.items()}, "saved", OUT)
