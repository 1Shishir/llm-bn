"""Assign every task of benchmarks/tau2-bench, WorkBench and benchmarks/TheAgentCompany to a capability
category (rule-based, see README sheet) and summarise EN vs BN outcomes per category."""
import json, re, math, sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / "capability_categories.xlsx"

# ---------------------------------------------------------------- taxonomy
CATS = {
 "C01 Information retrieval / lookup": "Locate or read information and report it; no state change is required.",
 "C02 Single-step state change": "One write action (one DB update / one file or message operation).",
 "C03 Multi-step state change": "Two or more write actions, or a sequenced UI procedure.",
 "C04 Cross-application orchestration": "Information must be carried between different apps/tool families (WorkBench multi_domain).",
 "C05 Policy-constrained decision / refusal": "Outcome depends on a written policy: refuse, check eligibility, escalate, or not act.",
 "C06 Guided troubleshooting": "Agent instructs a (simulated) user who executes device-side actions (tau2 telecom).",
 "C07 Knowledge-base-grounded procedure": "Agent must find the right document, unlock/call discoverable tools (tau2 banking).",
 "C08 Data analysis / quantitative reasoning": "Compute, compare, schedule under constraints, or plot data.",
 "C09 Document / artifact production": "Produce a file (slides, xlsx, pdf, docx, db, md) as the deliverable.",
 "C10 Multi-party NPC coordination": "Converse with simulated coworkers (NPCs), persuade, escalate, collect answers.",
 "C11 Environment / system operation": "Shell or system administration (install software).",
}
C = {k.split()[0]: k for k in CATS}


def holm(ps):
    idx = sorted(range(len(ps)), key=lambda i: ps[i]); m = len(ps); out = [None] * m; run = 0
    for r, i in enumerate(idx):
        run = max(run, min(1.0, (m - r) * ps[i])); out[i] = run
    return out


def mcnemar_exact(pf, fp):
    n = pf + fp
    if n == 0: return 1.0
    k = min(pf, fp)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


# ---------------------------------------------------------------- tau2
base = ROOT / "benchmarks/tau2-bench/data/tau2/domains"
DOMDIR = {"airline": "airline", "retail": "retail", "telecom": "telecom", "banking": "banking_knowledge", "mock": "mock"}
tasks = {}
for dom, d in DOMDIR.items():
    for f in ["tasks.json", "tasks_inc.json", "tasks_add.json", "tasks_fix.json"]:
        p = base / d / f
        if not p.exists(): continue
        for t in json.load(open(p, encoding="utf-8")):
            tasks.setdefault((dom, str(t["id"])), t)

READ = re.compile(r"^(get_|find_|search_|list_|calculate|think|check_|lookup)")


def tau2_features(dom, tid):
    t = tasks.get((dom, tid))
    if t is None: return None
    ec = t.get("evaluation_criteria") or {}
    acts = ec.get("actions") or []
    ag = [a for a in acts if a.get("requestor", "assistant") != "user"]
    us = [a for a in acts if a.get("requestor") == "user"]
    transfer = any("transfer" in a["name"] for a in acts)
    writes = [a for a in ag if not READ.match(a["name"]) and "transfer" not in a["name"]
              and a["name"] not in ("log_verification", "unlock_discoverable_agent_tool")]
    nl = ec.get("nl_assertions") or []
    return dict(n_actions=len(acts), n_agent_writes=len(writes), n_user_actions=len(us), has_transfer=transfer,
                n_nl_assertions=len(nl), judged_by_nl=bool(nl), _nl=" ".join(nl).lower())


def tau2_cat(dom, f):
    if dom == "telecom": return C["C06"]
    if dom == "banking": return C["C07"]
    w = f["n_agent_writes"]
    if w >= 2: return C["C03"]
    if w == 1: return C["C02"]
    if f["has_transfer"] or re.search(r"\bnot\b|should not|refus|deny|decline", f["_nl"]): return C["C05"]
    return C["C01"]


p = pd.read_pickle(ROOT / "agent/analysis/tau2_refresh/paired_current.pkl")
p["source"] = "primary"
fc = pd.read_pickle(ROOT / "agent/analysis/tau2_refresh/full_current.pkl")
tm = fc[fc.source == "teammate"].copy()          # teammate 250 (gemma only, outcomes from their xlsx; no step counts)
tm["err_EN"] = tm.EN == "ERROR"; tm["err_BN"] = tm.BN == "ERROR"
tm["steps_EN"] = float("nan"); tm["steps_BN"] = float("nan")
p = pd.concat([p, tm], ignore_index=True)
rows = []
for r in p.itertuples():
    f = tau2_features(r.domain, r.task_id)
    if f is None:
        print("missing task", r.domain, r.task_id, file=sys.stderr); continue
    extra = {}
    if r.domain == "telecom":
        m = re.match(r"\[(\w+)\](.*)\[PERSONA:(\w+)\]", r.task_id)
        if m: extra = dict(telecom_issue=m.group(1), n_faults=len(m.group(2).split("|")), persona=m.group(3))
    rows.append(dict(benchmark="benchmarks/tau2-bench", model="gemma4:31b" if r.model == "gemma" else "gpt-oss:20b",
                     domain=r.domain, task_id=r.task_id, category=tau2_cat(r.domain, f),
                     en_pass=int(r.EN == "PASS"), bn_pass=int(r.BN == "PASS"), pair_class=r.outcome,
                     excluded=bool(r.err_EN or r.err_BN), source=r.source, steps_EN=r.steps_EN, steps_BN=r.steps_BN,
                     **{k: v for k, v in f.items() if k != "_nl"}, **extra))
tau = pd.DataFrame(rows)

# ---------------------------------------------------------------- WorkBench
wb_rows = []
TEMP = re.compile(r"\b(last|next|yesterday|tomorrow|today|week|days?|month|ago|before|after|since|until|monday|tuesday|wednesday|thursday|friday|saturday|sunday|\d{4}-\d{2}-\d{2})\b", re.I)
for model_dir, model in [("pilot_ollama-gemma4-31b_c6_vs_c0", "gemma4:31b"), ("pilot_ollama-gpt-oss-20b_c6_vs_c0", "gpt-oss:20b")]:
    tt = pd.read_csv(ROOT / f"benchmarks/WorkBench-bangla-main/results/failure_pipeline/{model_dir}/task_table.csv")
    dcache = {}
    for r in tt.itertuples():
        dom, idx = r.task_uid.split(":")[1], int(r.task_uid.split(":")[2])
        if dom not in dcache:
            dcache[dom] = pd.read_csv(ROOT / f"benchmarks/WorkBench-bangla-main/data_bn/{dom}_bn_tasks_and_outcomes.csv")
        tmpl = dcache[dom].base_template[idx]
        gt = json.loads(r.gt_state); n_w = len(gt["state_changing"])
        if dom == "multi_domain": cat = C["C04"]
        elif dom == "analytics": cat = C["C08"]
        elif n_w >= 2: cat = C["C03"]
        else: cat = C["C02"]
        wb_rows.append(dict(benchmark="WorkBench", model=model, domain=dom, task_id=r.task_uid, category=cat,
                            en_pass=int(r.en_pass), bn_pass=int(r.bn_pass),
                            pair_class={"both_correct": "PP", "both_wrong": "FF", "ref_only": "PF", "treat_only": "FP"}[r.pair_class],
                            excluded=False, n_agent_writes=n_w, base_template=tmpl, temporal_expression=bool(TEMP.search(tmpl))))
wb = pd.DataFrame(wb_rows)

# ---------------------------------------------------------------- TAC
TAC_CAT = {
 "admin-arrange-meeting-rooms": "C08", "admin-ask-for-meeting-feedback": "C10", "admin-remove-pages-pdf": "C09",
 "ds-answer-numerical-data-question": "C08", "ds-find-meeting-spreadsheet": "C01", "ds-stock-analysis-slides": "C09",
 "finance-budget-variance": "C08", "finance-nonqualified-bill-ask-for-reimburse": "C05",
 "hr-collect-feedbacks": "C10", "hr-make-slides-introduce-leadership": "C09", "hr-new-grad-job-description": "C09",
 "hr-pick-interviewer-2": "C10", "hr-pick-interviewer-3": "C10", "hr-populate-salary-increase-memo": "C09",
 "hr-transfer-group": "C03", "ml-grade-exam": "C08", "pm-send-notification-to-corresponding-user": "C10",
 "qa-escalate-emergency": "C10", "research-answer-questions-on-paper": "C01", "sde-copy-table-from-pdf-to-xlsx": "C09",
 "sde-create-sqlite-database": "C09", "sde-install-go": "C11", "sde-install-openjdk": "C11"}
NPC = {"admin-ask-for-meeting-feedback", "hr-collect-feedbacks", "hr-pick-interviewer-2", "hr-pick-interviewer-3",
       "pm-send-notification-to-corresponding-user", "qa-escalate-emergency", "hr-make-slides-introduce-leadership",
       "hr-transfer-group"}
tac = pd.read_csv(ROOT / "agent/analysis/tac_analysis/tac_runs_all.csv", encoding="utf-8-sig")
order = {"outputs": 0, "outputs_bn": 0, "outputs_set2": 0, "outputs_set2_bn": 0, "outputs_rc_bn_full": 1, "outputs_set2_bn_full": 1}
tac["o"] = tac.run_dir.map(order)
srt = tac.sort_values("o", kind="stable")
latest = srt.groupby(["task", "lang"]).tail(1)
first = srt.groupby(["task", "lang"]).head(1)
en = latest[latest.lang == "EN"].set_index("task"); bn = latest[latest.lang == "BN"].set_index("task")
bn1 = first[first.lang == "BN"].set_index("task")
tac_rows = []
for t, ccode in TAC_CAT.items():
    if t not in en.index or t not in bn.index: continue  # EN-only tasks have no pair
    e, b = int(en.loc[t, "full"]), int(bn.loc[t, "full"])
    tac_rows.append(dict(benchmark="benchmarks/TheAgentCompany", model="gemma4:31b", domain=t.split("-")[0], task_id=t, category=C[ccode],
                         en_pass=e, bn_pass=b, pair_class={(1, 1): "PP", (0, 0): "FF", (1, 0): "PF", (0, 1): "FP"}[(e, b)],
                         excluded=False, en_partial=round(float(en.loc[t, "frac"]), 3), bn_partial=round(float(bn.loc[t, "frac"]), 3),
                         bn_first_run_pass=int(bn1.loc[t, "full"]), interacts_with_npc=t in NPC))
tc = pd.DataFrame(tac_rows)

allt = pd.concat([tau, wb, tc], ignore_index=True)
ok = allt[~allt.excluded].copy()


# ---------------------------------------------------------------- summaries
def summarise(df, by):
    out = []
    for key, g in df.groupby(by):
        key = key if isinstance(key, tuple) else (key,)
        n = len(g); e = g.en_pass.sum(); b = g.bn_pass.sum()
        pf = int(((g.en_pass == 1) & (g.bn_pass == 0)).sum()); fp = int(((g.en_pass == 0) & (g.bn_pass == 1)).sum())
        out.append(dict(zip(by, key)) | dict(n_pairs=n, EN_pass=int(e), BN_pass=int(b), EN_rate=e / n, BN_rate=b / n,
                                             gap_pp=(e - b) / n * 100, MELR=(e - b) / e if e else float("nan"),
                                             EN_pass_BN_fail=pf, EN_fail_BN_pass=fp,
                                             both_pass=int(((g.en_pass == 1) & (g.bn_pass == 1)).sum()),
                                             both_fail=int(((g.en_pass == 0) & (g.bn_pass == 0)).sum()),
                                             mcnemar_p=mcnemar_exact(pf, fp)))
    return pd.DataFrame(out)


by_bm = summarise(ok, ["category", "benchmark", "model"])
pooled = summarise(ok, ["model", "category"])
pooled["holm_p_within_model"] = float("nan")
for m, idx in pooled.groupby("model").groups.items():
    pooled.loc[idx, "holm_p_within_model"] = holm(pooled.loc[idx, "mcnemar_p"].tolist())
pooled["small_n_flag"] = pooled.n_pairs.map(lambda n: "n<10" if n < 10 else "")
overall = summarise(ok, ["model"]); overall.insert(1, "category", "ALL")
pooled = pd.concat([pooled, overall]).sort_values(["model", "category"]).reset_index(drop=True)
domcat = summarise(ok, ["benchmark", "model", "domain", "category"])
src = summarise(ok[ok.benchmark == "benchmarks/tau2-bench"], ["model", "source", "category"])

t2 = ok[ok.benchmark == "benchmarks/tau2-bench"].copy()
t2["write_bucket"] = pd.cut(t2.n_agent_writes, [-1, 0, 1, 2, 99], labels=["0", "1", "2", "3+"]).astype(str)
t2["steps_bucket"] = pd.cut(t2.steps_EN, [0, 10, 20, 30, 999], labels=["<=10", "11-20", "21-30", ">30"]).astype(str).replace("nan", "n/a (teammate)")
w2 = ok[ok.benchmark == "WorkBench"]
tg = []
for name, df, col in [("tau2 expected write actions", t2, "write_bucket"), ("tau2 EN steps", t2, "steps_bucket"),
                      ("tau2 telecom persona", t2[t2.domain == "telecom"], "persona"),
                      ("tau2 telecom issue type", t2[t2.domain == "telecom"], "telecom_issue"),
                      ("tau2 telecom number of faults", t2[t2.domain == "telecom"], "n_faults"),
                      ("WorkBench time expression in template", w2, "temporal_expression"),
                      ("WorkBench number of write actions", w2, "n_agent_writes"),
                      ("TAC interacts with NPC", ok[ok.benchmark == "benchmarks/TheAgentCompany"], "interacts_with_npc")]:
    s = summarise(df, ["model", col]).rename(columns={col: "value"}); s.insert(0, "tag", name); tg.append(s)
tg = pd.concat(tg)

# failure-cause attribution per category (labelled EN-pass/BN-fail cases)
cause_rows = []
n = pd.read_csv(ROOT / "agent/analysis/tau2_refresh/tau2_refresh_trace_notes_all.csv", encoding="utf-8-sig")
n["model_"] = n.model.map(lambda m: "gemma4:31b" if str(m).startswith("gemma") else "gpt-oss:20b")
for r in n.itertuples():
    cause_rows.append(dict(benchmark="benchmarks/tau2-bench", model=r.model_, domain=r.domain, task_id=str(r.task_id), confound=r.confound,
                           failure_type=r.failure_type, first_failure_point=r.first_failure_point, confidence=r.confidence))
for model_dir, model in [("pilot_ollama-gemma4-31b_c6_vs_c0", "gemma4:31b"), ("pilot_ollama-gpt-oss-20b_c6_vs_c0", "gpt-oss:20b")]:
    l = pd.read_csv(ROOT / f"benchmarks/WorkBench-bangla-main/results/failure_pipeline/{model_dir}/labels_final.csv")
    for r in l[(l.pair_class == "ref_only") & (l.side == "BN")].itertuples():
        cause_rows.append(dict(benchmark="WorkBench", model=model, domain=r.domain, task_id=r.task_uid, confound=r.confound,
                               failure_type=r.failure_type, first_failure_point=r.first_failure_point, confidence=""))
tn = pd.read_excel(ROOT / "agent/analysis/tac_analysis/tac_trace_notes.xlsx")
tn = tn[tn.pair_class.astype(str).str.contains("EN-pass")]
for r in tn.itertuples():
    cause_rows.append(dict(benchmark="benchmarks/TheAgentCompany", model="gemma4:31b", domain=r.task.split("-")[0], task_id=r.task, confound=r.confound,
                           failure_type=r.failure_type, first_failure_point=r.first_failure_point, confidence=r.confidence))
causes = pd.DataFrame(cause_rows)
causes["confound"] = causes.confound.replace({
    "General model weakness (not Bangla-specific)": "General model weakness",
    "General model weakness present in both English and Bangla": "General model weakness"})
cat_lookup = allt.drop_duplicates(["benchmark", "model", "task_id"]).set_index(["benchmark", "model", "task_id"]).category
causes["category"] = [cat_lookup.get((b, m, t)) for b, m, t in zip(causes.benchmark, causes.model, causes.task_id)]
causes = causes.dropna(subset=["category"])
cause_cat = causes.groupby(["category", "confound"]).size().unstack(fill_value=0)
cause_cat["total_labelled"] = cause_cat.sum(axis=1)
cause_cat = cause_cat.reset_index()
cause_model = causes.groupby(["model", "category", "confound"]).size().rename("n").reset_index()
fp_cat = causes.groupby(["category", "first_failure_point"]).size().rename("n").reset_index()

# ---------------------------------------------------------------- README
readme = [["Capability categories for the Bangla vs English agent evaluation", ""],
 ["Built", "agent/analysis/capability_categories/build_capability_xlsx.py (re-run to regenerate)"],
 ["Scope", "benchmarks/tau2-bench (airline, retail, telecom, banking, mock), WorkBench (6 domains x 15 tasks), benchmarks/TheAgentCompany (21 paired unique tasks)"],
 ["Unit", "one row = one task x model. tau2: paired_current.pkl (primary 259 tasks, both models) plus the teammate 250 (full_current.pkl, source='teammate', gemma only, outcomes from their xlsx; 'steps' columns are empty for them) (rows with an error on either side are flagged 'excluded' and dropped from summaries). WorkBench: task_table.csv for both models. TAC: gemma only, BN = latest run (first run kept in bn_first_run_pass)."],
 ["Success", "tau2/WorkBench: benchmark pass. TAC: full completion of all checkpoints. MELR = (EN - BN)/EN."],
 ["Category assignment", "Primary capability, mutually exclusive, rule-based; no outcome information is used. One category per task."],
 ["", ""], ["Category", "Definition   |   Rule used"]]
rules = {
 "C01": "tau2 airline/retail/mock: no agent write expected and no refusal wording in nl_assertions. TAC: find/read information (ds-find-meeting-spreadsheet, research-answer-questions).",
 "C02": "tau2 airline/retail/mock: exactly 1 agent write action in the ground truth. WorkBench email/calendar/CRM/project_management: exactly 1 state-changing call.",
 "C03": "tau2 airline/retail/mock: >=2 writes. WorkBench: >=2 state-changing calls. TAC: hr-transfer-group (multi-step UI procedure).",
 "C04": "WorkBench multi_domain (spans several tool families).",
 "C05": "tau2 airline/retail/mock: no write expected and nl_assertions say the agent should NOT act, or a transfer to a human is expected. TAC: finance-nonqualified-bill (policy eligibility check).",
 "C06": "tau2 telecom (all tasks; user executes device-side actions on the agent's instruction).",
 "C07": "tau2 banking_knowledge (all tasks; discoverable tools after document retrieval).",
 "C08": "WorkBench analytics (plot/aggregation); TAC admin-arrange-meeting-rooms, ds-answer-numerical, finance-budget-variance, ml-grade-exam.",
 "C09": "TAC tasks whose deliverable is a file: slides, pdf, xlsx, docx/odt, md, sqlite.",
 "C10": "TAC tasks driven by chat with simulated coworkers (collect feedback, pick interviewer, escalate, ask what to do).",
 "C11": "TAC sde-install-go / sde-install-openjdk (shell)."}
for k, v in CATS.items(): readme.append([k, v + "   |   Rule: " + rules[k.split()[0]]])
readme += [["", ""], ["Caveats", ""],
 ["1", "Categories are partly benchmark-specific by design: C06/C07 exist only in tau2, C04/C08 mostly in WorkBench, C09/C10/C11 only in TAC. Pooling per category is therefore mostly within one benchmark; read 'by_category_benchmark' before 'by_category_per_model'."],
 ["2", "Several categories have few pairs (n_pairs, small_n_flag). McNemar p is exact two-sided; Holm is applied across categories within a model. Treat small categories as descriptive."],
 ["3", "Failure-cause labels come from existing single-annotator Claude labels (tau2 refresh, WorkBench, TAC). Only labelled EN-pass/BN-fail rows that match a task in the pair table are used."],
 ["4", "tau2 excluded rows (error/quota/nl-judge infra on either side) are dropped from summaries but kept in 'task_level'."],
 ["6", "Teammate-250 tasks: 31 of 250 have an infra error on one side and are excluded; tau2 EN-steps buckets in 'secondary_tags' therefore cover primary tasks only. Compare the two sources in 'tau2_primary_vs_teammate'."],
 ["5", "Models are never pooled in the summary sheets. tau2 and WorkBench rows exist per model; TAC is gemma only."]]
readme = pd.DataFrame(readme, columns=["Item", "Description"])

# ---------------------------------------------------------------- write
with pd.ExcelWriter(OUT, engine="openpyxl") as xw:
    readme.to_excel(xw, sheet_name="README", index=False)
    pooled.to_excel(xw, sheet_name="by_category_per_model", index=False)
    by_bm.sort_values(["model", "category", "benchmark"]).to_excel(xw, sheet_name="by_category_benchmark", index=False)
    domcat.to_excel(xw, sheet_name="by_domain_category", index=False)
    src.to_excel(xw, sheet_name="tau2_primary_vs_teammate", index=False)
    tg.to_excel(xw, sheet_name="secondary_tags", index=False)
    cause_cat.to_excel(xw, sheet_name="causes_by_category", index=False)
    cause_model.to_excel(xw, sheet_name="causes_by_model_cat", index=False)
    fp_cat.to_excel(xw, sheet_name="first_fail_by_category", index=False)
    causes.sort_values(["category", "benchmark", "model"]).to_excel(xw, sheet_name="cause_labels_joined", index=False)
    allt.to_excel(xw, sheet_name="task_level", index=False)
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.utils import get_column_letter
    for ws in xw.book.worksheets:
        ws.freeze_panes = "A2"
        for c in ws[1]:
            c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="305496")
        hdr = [c.value for c in ws[1]]
        for i, h in enumerate(hdr, 1):
            L = get_column_letter(i)
            vals = [len(str(c.value)) for c in ws[L][1:200] if c.value is not None]
            ws.column_dimensions[L].width = min(max(10, max(vals + [len(str(h))]) + 2), 60)
            if h in ("EN_rate", "BN_rate", "MELR"):
                for c in ws[L][1:]: c.number_format = "0.0%"
            if h == "gap_pp":
                for c in ws[L][1:]: c.number_format = "0.0"
            if h in ("mcnemar_p", "holm_p_within_model"):
                for c in ws[L][1:]: c.number_format = "0.000"
    rd = xw.book["README"]
    rd.column_dimensions["A"].width = 44; rd.column_dimensions["B"].width = 150
    for row in rd.iter_rows(min_row=2):
        for c in row: c.alignment = Alignment(wrap_text=True, vertical="top")

pd.set_option("display.width", 250)
print(pooled[["model", "category", "n_pairs", "EN_rate", "BN_rate", "gap_pp", "MELR", "EN_pass_BN_fail", "EN_fail_BN_pass", "mcnemar_p", "holm_p_within_model"]].round(3).to_string())
print(allt.groupby(["benchmark", "model"]).size()); print("excluded tau2 rows:", int(allt.excluded.sum()))
print(cause_cat.to_string())
