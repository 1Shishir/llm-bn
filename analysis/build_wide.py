import pandas as pd
df = pd.read_pickle("df.pkl")
ROOT = "./analysis"
DOMAINS = ["airline", "retail", "telecom", "banking", "mock"]
MODELS = {"gemma4-31b": "gemma", "gpt-oss": "oss"}
PART_RANK = {"100": 0, "inc": 1, "add": 2}
short = {"EN-pass/BN-pass": "PP", "EN-pass/BN-fail": "PF", "EN-fail/BN-pass": "FP", "EN-fail/BN-fail": "FF"}
df["rank"] = df.Part.map(PART_RANK)
df = df.sort_values(["Domain", "Model", "Benchmark_Task_ID", "rank"])
first = df.drop_duplicates(["Domain", "Model", "Benchmark_Task_ID"], keep="first")
extra = df[df.duplicated(["Domain", "Model", "Benchmark_Task_ID"], keep="first")]

out = {}
for dom in DOMAINS:
    f = first[first.Domain == dom]
    if f.empty: continue
    base = (f.sort_values("rank").drop_duplicates("Benchmark_Task_ID")
            [["Benchmark", "Domain", "Benchmark_Task_ID", "Task_Name", "Task_Description_EN", "Task_Description_BN", "Part"]]
            .reset_index(drop=True))
    for model, tag in MODELS.items():
        m = f[f.Model == model].set_index("Benchmark_Task_ID")
        cols = {"EN_Result": f"{tag}_EN", "BN_Result": f"{tag}_BN", "Paired_Outcome": f"{tag}_Outcome",
                "EN_Termination": f"{tag}_EN_Term", "BN_Termination": f"{tag}_BN_Term",
                "EN_Steps": f"{tag}_EN_Steps", "BN_Steps": f"{tag}_BN_Steps",
                "EN_Trace": f"{tag}_EN_Trace", "BN_Trace": f"{tag}_BN_Trace"}
        sub = m[list(cols)].rename(columns=cols)
        base = base.merge(sub, left_on="Benchmark_Task_ID", right_index=True, how="left")
    notes = []
    for tid in base.Benchmark_Task_ID:
        e = extra[(extra.Domain == dom) & (extra.Benchmark_Task_ID == tid)]
        notes.append("; ".join(f"{r.Model} rerun in part '{r.Part}': EN={r.EN_Result} BN={r.BN_Result}" for r in e.itertuples()))
    base["Also_Run_In_Other_Part"] = notes
    for c in ["Failure_Type", "First_Failure_Point", "Confound", "Root_Cause_Note"]:
        base[c] = ""
    for tag in MODELS.values():
        base[f"{tag}_Outcome"] = base[f"{tag}_Outcome"].fillna("not run")
    out[dom] = base

summ = []
for dom, b in out.items():
    for model, tag in MODELS.items():
        vc = b[f"{tag}_Outcome"].value_counts()
        summ.append(dict(Domain=dom, Model=model, Unique_Tasks=len(b), **{k: int(vc.get(k, 0)) for k in
            ["EN-pass/BN-pass", "EN-pass/BN-fail", "EN-fail/BN-pass", "EN-fail/BN-fail", "EXCLUDED (infra error)", "not run"]}))
with pd.ExcelWriter(f"{ROOT}/paired_table_by_domain.xlsx", engine="openpyxl") as w:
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
print({d: len(b) for d, b in out.items()})
