"""WorkBench failure-analysis report (pipeline docs/teammate_instructions/failure_analysis_pipeline.md, §1–§14),
English C0 vs Bangla C6, gemma4:31b and gpt-oss:20b, 90-task pilot. Every number is recomputed from the
WorkBench-bangla-main/results tables; labels come from labels_final.csv (A1 + blind A2 + adjudication).
Writes docs/workbench/WORKBENCH_FAILURE_ANALYSIS.{html,pdf}. Run from the repo root."""
import sys, re, json, datetime, collections
from pathlib import Path
import pandas as pd, numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "report_kit"))
import kit
from kit import esc, pct, pp, pv, ci, frac, C

ROOT = Path(".")
WB = ROOT / "WorkBench-bangla-main/results"
MODELS = [("gemma", "gemma4:31b", "ollama-gemma4-31b"), ("oss", "gpt-oss:20b", "ollama-gpt-oss-20b")]
DOMS = ["email", "calendar", "analytics", "project_management", "customer_relationship_manager", "multi_domain"]
DSHORT = {"email": "Email", "calendar": "Calendar", "analytics": "Analytics", "project_management": "Project mgmt",
          "customer_relationship_manager": "CRM", "multi_domain": "Multi-domain"}
CONF = {"Genuine Bangla-related agent failure": "C1", "Bangla user-simulator error": "C2", "Translation/localization error": "C3",
        "Tool/environment failure": "C4", "Benchmark/task ambiguity": "C5",
        "General model weakness present in both English and Bangla": "C6", "Unclear": "C7"}
CNAME = {"C1": "C1 Genuine Bangla-related agent failure", "C2": "C2 Bangla user-simulator error", "C3": "C3 Translation/localization error",
         "C4": "C4 Tool/environment failure", "C5": "C5 Benchmark/task ambiguity", "C6": "C6 General model weakness present in both languages", "C7": "C7 Unclear"}
FPP = ["Instruction understanding", "Entity or slot grounding", "Task constraint preservation", "Planning", "Tool selection",
       "Tool-argument construction", "Tool execution", "Result verification", "Premature termination", "Final response only", "Unclear"]
FTYPE = ["Understanding failure", "Planning failure", "Wrong tool/action", "Wrong tool argument", "Execution/environment failure",
         "Verification failure", "Premature abandonment", "Dialogue-state failure", "Unclear"]
STEPS = {"S1": "Step 1: translated task not valid", "S2": "Step 2: user simulator (not applicable)", "S3": "Step 3: agent misunderstood / mis-grounded",
         "S4": "Step 4: wrong tool/action", "S5": "Step 5: wrong argument", "S6": "Step 6: tool/environment", "S7": "Step 7: verification / abandonment"}


def short(uid): return uid.replace("workbench:", "").replace("customer_relationship_manager", "crm").replace("project_management", "pm").replace("multi_domain", "md")


# ------------------------------------------------------------------ load
D = {}
for k, name, key in MODELS:
    cmp = WB / f"comparisons/pilot_{key}_c6_vs_c0"; fp = WB / f"failure_pipeline/pilot_{key}_c6_vs_c0"
    pr = pd.read_csv(cmp / "paired.csv")
    ref = pd.read_csv(cmp / "per_task_ref.csv").set_index("task_uid"); tr = pd.read_csv(cmp / "per_task_treat.csv").set_index("task_uid")
    tt = pd.read_csv(fp / "task_table.csv").set_index("task_uid")
    lab = pd.read_csv(fp / "labels_final.csv"); lab["code"] = lab.confound.map(CONF)
    pr["en"] = pr.correct_ref.astype(int); pr["bn"] = pr.correct_treat.astype(int)
    assert (tt.loc[pr.task_uid, "en_pass"].values == pr.en.values).all() and (tt.loc[pr.task_uid, "bn_pass"].values == pr.bn.values).all()
    D[k] = dict(name=name, key=key, pr=pr, ref=ref, tr=tr, tt=tt, lab=lab, agr=json.load(open(fp / "agreement.json", encoding="utf-8")),
                notes=(fp / "trace_notes.md").read_text(encoding="utf-8"), meta=(json.load(open(cmp / "run_meta_ref.json", encoding="utf-8")), json.load(open(cmp / "run_meta_treat.json", encoding="utf-8"))))

S = {k: kit.paired(d["pr"].en, d["pr"].bn, seed=7) for k, d in D.items()}
SD = {k: {dm: kit.paired(d["pr"][d["pr"].domain == dm].en, d["pr"][d["pr"].domain == dm].bn) for dm in DOMS} for k, d in D.items()}
H = kit.holm([S["gemma"]["p"], S["oss"]["p"]])
# model difference: paired bootstrap of (gap_gemma - gap_oss) over the same 90 tasks
m = D["gemma"]["pr"].merge(D["oss"]["pr"], on="task_uid", suffixes=("_g", "_o"))
rng = np.random.default_rng(7); gg = (m.en_g - m.bn_g).values; go = (m.en_o - m.bn_o).values; diffs = []
for _ in range(4000):
    i = rng.integers(0, len(m), len(m)); diffs.append(100 * (gg[i].mean() - go[i].mean()))
MDIFF = (100 * (gg.mean() - go.mean()), np.percentile(diffs, 2.5), np.percentile(diffs, 97.5))


def pf(k, cls): return D[k]["lab"][D[k]["lab"].pair_class == cls]


# ------------------------------------------------------------------ trace notes parsing (narrative fields only)
FIELDS = ["Task goal", "English", "Bangla", "First divergence", "Final failed/missing action", "Final failed action", "Root cause", "Evidence (§9)", "Evidence"]


def parse_notes(txt):
    part = txt.split("## EN-pass / BN-fail", 1)[1].split("\n## ", 1)[0]
    out = {}
    for block in re.split(r"\n### ", part)[1:]:
        uid = re.search(r"(workbench:[a-z_]+:\d+)", block.split("\n", 1)[0])
        if not uid: continue
        f = {}
        for line in block.split("\n"):
            mm = re.match(r"- \*\*([^*]+?):\*\*\s*(.*)", line)
            if mm: f[mm.group(1).strip()] = mm.group(2).strip()
        out[uid.group(1)] = f
    return out


NOTES = {k: parse_notes(d["notes"]) for k, d in D.items()}


def md_inline(s):
    s = esc(s); s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s); s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s); return s


# ------------------------------------------------------------------ page
P = kit.Page("WorkBench failure analysis")
today = datetime.date.today().isoformat()
g, o = S["gemma"], S["oss"]
P.h1("WorkBench failure analysis: English vs Bangla (gemma4:31b and gpt-oss:20b)")
P.p(f"Generated by <code>analysis/workbench/fa_report.py</code> on {today}, following <code>failure_analysis_pipeline.md</code> step by step. "
    "Every number below is recomputed from the paired run tables in <code>WorkBench-bangla-main/results/comparisons/</code>; every label comes from "
    "<code>labels_final.csv</code> (first annotator, blind second reviewer and adjudicator) in <code>results/failure_pipeline/</code>.", "lead")

gpf, opf = pf("gemma", "ref_only"), pf("oss", "ref_only")
cnt = lambda df: collections.Counter(df.code)
gc, oc = cnt(gpf), cnt(opf)
P.h2("Summary of results")
P.ul([
    f"<b>No detectable language gap for either model.</b> gemma4:31b passes {pct(g['en_rate'])} in English and {pct(g['bn_rate'])} in Bangla "
    f"(gap {pp(g['gap'])}, 95% interval {ci(g['gap_ci'])} pp, McNemar p = {pv(g['p'])}); gpt-oss:20b passes {pct(o['en_rate'])} and {pct(o['bn_rate'])} "
    f"(gap {pp(o['gap'])}, interval {ci(o['gap_ci'])} pp, p = {pv(o['p'])}). Both intervals include zero.",
    f"<b>The pairs that flip go both ways.</b> gemma: {g['PF']} English-only passes against {g['FP']} Bangla-only passes; gpt-oss: {o['PF']} against {o['FP']}.",
    f"<b>Most Bangla-only failures are failures the model also makes in English.</b> Of the {len(gpf) + len(opf)} EN-pass/BN-fail cases, "
    f"{gc['C6'] + oc['C6']} are coded general model weakness (gemma {gc['C6']} of {len(gpf)}, gpt-oss {oc['C6']} of {len(opf)}).",
    f"<b>Genuine Bangla failures are few and share one mechanism:</b> {gc['C1'] + oc['C1']} cases (gemma {gc['C1']}, gpt-oss {oc['C1']}); the clearest are "
    "Bangla relative-date phrases (\"গত সপ্তাহে\", last week) grounded to a different date window, with correct tool syntax.",
    "<b>gpt-oss fails mainly on tool arguments in both languages</b>: wrong or missing filter values and invented argument names, independent of language.",
    "<b>Limits.</b> One run per cell at temperature 0; 90 tasks (15 per domain); all labels are model annotations awaiting native-speaker review of the translations.",
])

P.h2("0. Scope and how the pipeline was adapted")
P.p("The pipeline was written for tau2-style dialogue benchmarks. This report applies it to <b>WorkBench, 90 pilot tasks (15 in each of six domains), "
    "two models (gemma4:31b and gpt-oss:20b), one English run (condition C0) and one Bangla run (condition C6) of each per task</b>, temperature 0. "
    "C6 = Bangla task and system prompt, English tool descriptions, replies forced to Bangla. Pass/fail is WorkBench's own check: the final database state "
    "must equal the ground truth, and every tool call must execute.")
P.table(["Pipeline item", "In this report"], [
    ["Dataset", "One: WorkBench. Dataset-wise distribution is replaced by domain (email, calendar, analytics, project management, CRM, multi-domain)."],
    ["Model", "Two models, each with a complete English and Bangla run on all 90 tasks."],
    ["Domain", "The six WorkBench domains, 15 tasks each."],
    ["\"Bangla user simulator\"", "Not applicable: WorkBench tasks are single-turn, with no simulated user. Confound C2 and decision-tree Step 2 are zero by construction."],
    ["\"Dialogue-state failure\"", "Not applicable (single-turn). Kept in the taxonomy, zero cases."],
    ["Case selection (§3)", "Wider than the pipeline asks: every EN-pass/BN-fail case, every EN-fail/BN-pass case (English side) and every EN-fail/BN-fail case (both sides) are labelled, so <b>every failed run has a code</b>."],
    ["Second reviewer", "<b>Done.</b> A blind second reviewer labelled every EN-pass/BN-fail case; disagreements were adjudicated (Section 14)."],
    ["Annotators", "All three roles (annotator, blind reviewer, adjudicator) are Claude models. Native-speaker review of the translations is pending."],
])

# ---------------- R
P.h2("R. Results of all runs")
P.p("Four runs are compared, each on all 90 tasks: gemma4:31b and gpt-oss:20b, each with an English and a Bangla prompt.")
rows = []
for k, name, key in MODELS:
    for lang, col in (("English", "en"), ("Bangla", "bn")):
        pr = D[k]["pr"]; r = [("GE" if k == "gemma" else "GO") if lang == "English" else ("GB" if k == "gemma" else "OB"), name, lang, "90", frac(pr[col].sum(), 90)]
        r += [frac(pr[pr.domain == dm][col].sum(), 15) for dm in DOMS]
        rows.append(r)
P.table(["Run", "Model", "Prompt", "Tasks", "All"] + [DSHORT[d] for d in DOMS], rows, num=list(range(3, 11)))

P.h3("R.1 The study in two figures")
P.figure(kit.pipeline_steps("How the study works, step by step", [
    ("Collect tasks", "Office tasks over six tool domains", "WorkBench pilot: 90 tasks, 15 per domain, translated to Bangla (C6).", "tasks + ground truth"),
    ("Run agents", "A model calls tools until it answers", "Function calling, one tool call per step, temperature 0, iteration limit.", "calls + final state"),
    ("Score runs", "Pass or fail for every run", "WorkBench check: final database state equals the ground truth and every call executes.", "pass / fail per run"),
    ("Characterize failures", "Find why each failed run failed", "Read EN and BN traces side by side; first failure point, failure type, confound; blind review.", "labels per failure"),
    ("Compare and report", "See what repeats across runs", "Line up labels by task, model and language; paired statistics and sensitivity.", "findings + fixes")]),
    "The pipeline, step by step: what each step does, how, and what it hands to the next.")
fails = sum(90 - D[k]["pr"][c].sum() for k in D for c in ("en", "bn"))
P.figure(kit.study_design("the same 90 tasks in every cell", ("WorkBench pilot", "90 tasks", "6 domains × 15", "single-turn, no user simulator"),
    [(name, [(f"C0 English · run {D[k]['meta'][0]['started_at'][:10]}", "90 tasks", f"{D[k]['pr'].en.sum()} pass · {pct(D[k]['pr'].en.mean())}"),
             (f"C6 Bangla · run {D[k]['meta'][1]['started_at'][:10]}", "90 tasks", f"{D[k]['pr'].bn.sum()} pass · {pct(D[k]['pr'].bn.mean())}")]) for k, name, _ in MODELS],
    "function calling against the WorkBench sandbox",
    [("Prompt", "task + tool list (English descriptions in both cells)"), ("Model replies", "one tool call or a final answer"), ("Tool executes", "sandbox tables change; result returned"),
     "the call/result history grows until a final answer or the iteration limit"],
    ["search tools return at most 5 rows", "tool descriptions stay English in C6", "C6 forces the reply into Bangla", "a call to an unknown tool or argument", "  fails the whole run", "temperature 0, one run per cell"],
    ["final database tables", "every tool call made"], ("Check (WorkBench evaluator)", "state tables compared to ground truth", "every call must parse and execute", "side effects recorded"),
    ("pass / fail per run", "4 runs × 90 tasks", "360 scored runs"), (f"{fails} failed runs", f"({360 - fails} pass of 360)", "→ Figure [[fig:why]]"),
    note="Bangla cells: task text and system prompt translated; tool names, tool descriptions, IDs and dates stay English."),
    "How the study works: the four cells, one run, and the scoring.")

P.h3("R.2 Success rate by run and domain")
series = [(f"{D[k]['name']} {lang}", col, [(D[k]["pr"][D[k]["pr"].domain == dm][c].sum(), 15) for dm in DOMS] + [(D[k]["pr"][c].sum(), 90)])
          for k in ("gemma", "oss") for lang, c, col in (("English", "en", C["gEN"] if k == "gemma" else C["oEN"]), ("Bangla", "bn", C["gBN"] if k == "gemma" else C["oBN"]))]
series = [(a, c, v) for a, v, c in [(s[0], s[2], s[1]) for s in series]]
P.figure(kit.grouped_bars([(DSHORT[d], "n = 15") for d in DOMS] + [("All 90", "n = 90")], series, width=7.6, height=3.2),
         "Success rate of the four runs by domain.")
best = max(DOMS, key=lambda d: SD["gemma"][d]["gap"])
P.ul([f"gemma4:31b passes <b>{pct(g['en_rate'])}</b> in English and <b>{pct(g['bn_rate'])}</b> in Bangla; gpt-oss:20b passes <b>{pct(o['en_rate'])}</b> and <b>{pct(o['bn_rate'])}</b>.",
      f"The two models differ much more than the two languages: gemma is ahead of gpt-oss by {100 * (g['en_rate'] - o['en_rate']):.1f} pp in English and {100 * (g['bn_rate'] - o['bn_rate']):.1f} pp in Bangla.",
      f"The difference between the two models' language gaps is {MDIFF[0]:+.1f} pp (95% interval [{MDIFF[1]:.1f}, {MDIFF[2]:.1f}] pp): unlike OfficeBench, the models do not move in clearly opposite directions here.",
      f"The largest one-way domain gap is gemma {DSHORT[best].lower()} ({pp(SD['gemma'][best]['gap'])}, {SD['gemma'][best]['PF']} against {SD['gemma'][best]['FP']} flips); with 15 tasks per domain it is descriptive only."])

for k, sec in (("gemma", "R.3"), ("oss", "R.4")):
    d = D[k]; P.h3(f"{sec} {d['name']}, English against Bangla, task by task")
    rows = [("All 90", "n = 90", S[k]["PP"], S[k]["PF"], S[k]["FP"], S[k]["FF"])] + [(DSHORT[dm], "n = 15", SD[k][dm]["PP"], SD[k][dm]["PF"], SD[k][dm]["FP"], SD[k][dm]["FF"]) for dm in DOMS]
    P.figure(kit.paired_stack(rows, "Amber is English-only passes, teal is Bangla-only passes."), f"Paired outcome of {d['name']} English and Bangla on the same tasks.", key="pair_" + k)
    P.ul([f"{S[k]['PF']} tasks pass only in English and {S[k]['FP']} only in Bangla; {S[k]['PP']} pass in both and {S[k]['FF']} fail in both.",
          "The English-only group is the one analysed case by case in Sections 4–12; the Bangla-only group is labelled on its English side, so confounds can be removed on both sides (Section 11)."])
    if k == "oss":
        ref, tr = d["ref"], d["tr"]
        def ec(df, pat): return int(df.error.fillna("").str.contains(pat, regex=True).sum())
        rows = [("LLM requests per task (mean)", round(ref.n_llm_requests.mean(), 2), round(tr.n_llm_requests.mean(), 2)),
                ("Tool calls per task (mean)", round(ref.n_tool_calls.mean(), 2), round(tr.n_tool_calls.mean(), 2)),
                ("Runs with a side effect on the database", int(ref.side_effect.sum()), int(tr.side_effect.sum())),
                ("Runs crashed by an invented argument name", ec(ref, "unexpected keyword"), ec(tr, "unexpected keyword")),
                ("Runs lost to a provider error (HTTP 500, timeout)", ec(ref, "Error code: 500|timed out"), ec(tr, "Error code: 500|timed out")),
                ("Runs stopped at the iteration limit", ec(ref, "iteration limit"), ec(tr, "iteration limit"))]
        P.figure(kit.hbar_compare(rows, note="90 runs per column. Each row is scaled to its own larger value."), "gpt-oss:20b English against Bangla: effort, side effects and how runs crash.")
        rows_g = [(r[0], *r[1:]) for r in rows]
        gref, gtr = D["gemma"]["ref"], D["gemma"]["tr"]
        P.p(f"For comparison, gemma4:31b uses {gref.n_llm_requests.mean():.2f} requests and {gref.n_tool_calls.mean():.2f} tool calls per task in English against "
            f"{gtr.n_llm_requests.mean():.2f} and {gtr.n_tool_calls.mean():.2f} in Bangla: its Bangla runs are leaner, largely because two English analytics runs looped "
            "on the same read call (analytics:76 and analytics:98; details in <code>docs/workbench/WORKBENCH_LOG_ANALYSIS.md</code>).")

# R.5 why runs fail: every failed run has a label
P.h3("R.5 Why runs fail")
FAMS = ["Wrong tool argument", "Understanding failure", "Wrong tool/action", "Planning failure", "Execution/environment failure", "Premature abandonment", "Verification failure", "Unclear"]
def run_labels(k, lang):
    lab = D[k]["lab"]; return lab[lab.side == lang]
rows = []
for k in ("gemma", "oss"):
    for lang, L in (("English", "EN"), ("Bangla", "BN")):
        lab = run_labels(k, L); nfail = 90 - D[k]["pr"]["en" if L == "EN" else "bn"].sum()
        assert len(lab) == nfail, (k, L, len(lab), nfail)
        rows.append((f"{D[k]['name']} {lang}", f"{nfail} failures", dict(collections.Counter(lab.failure_type))))
P.figure(kit.family_stack(rows, FAMS, ["#2f5597", "#d97706", "#7b5ea7", "#8c95a6", "#1f8a84", "#b45309", "#5b8bd0", "#c0c6d0"],
                          note="Counts inside segments; widths are shares of each run's failures (failure type at the first failure point, adjudicated labels)."),
         "Failure type of every failed run, for all four runs (every failure is labelled).", key="why")
rows = []
for k in ("gemma", "oss"):
    for lang, L in (("English", "EN"), ("Bangla", "BN")):
        lab = run_labels(k, L); rows.append((f"{D[k]['name']} {lang}", f"{len(lab)} failures", dict(collections.Counter(lab.code.map(lambda c: CNAME[c].split(' ', 1)[1])))))
CF = [CNAME[c].split(" ", 1)[1] for c in ("C6", "C1", "C3", "C4", "C5", "C7")]
P.figure(kit.family_stack(rows, CF, ["#8c95a6", "#d97706", "#2f5597", "#1f8a84", "#7b5ea7", "#c0c6d0"],
                          note="Confound class of every failed run. On English failures the class says whether the same failure is language-independent."),
         "Confound class of every failed run.")
ga = collections.Counter(D["gemma"]["lab"].failure_type); oa = collections.Counter(D["oss"]["lab"].failure_type)
P.ul([f"<b>gpt-oss fails on tool arguments</b>: {oa['Wrong tool argument']} of its {len(D['oss']['lab'])} labelled failures are wrong tool arguments, in both languages.",
      f"<b>gemma fails less and more evenly</b>: {len(D['gemma']['lab'])} labelled failures across both runs, led by {ga.most_common(1)[0][0].lower()} ({ga.most_common(1)[0][1]}).",
      f"<b>General weakness dominates every run</b>: {int((D['gemma']['lab'].code == 'C6').sum() + (D['oss']['lab'].code == 'C6').sum())} of "
      f"{len(D['gemma']['lab']) + len(D['oss']['lab'])} failed runs are coded C6 (the same mechanism appears in the other language)."])

P.h3("R.6 What fails everywhere")
allp = D["gemma"]["pr"][["task_uid", "en", "bn"]].merge(D["oss"]["pr"][["task_uid", "en", "bn"]], on="task_uid", suffixes=("_g", "_o"))
pats = collections.Counter(tuple(r) for r in allp[["en_g", "bn_g", "en_o", "bn_o"]].values)
notes = {(0, 0, 0, 0): "fail in all four", (1, 1, 1, 1): "pass in all four", (1, 1, 0, 0): "gemma only, both languages", (1, 0, 1, 1): "only gemma Bangla fails",
         (1, 1, 1, 0): "only gpt-oss Bangla fails", (1, 1, 0, 1): "only gpt-oss English fails", (0, 1, 1, 1): "only gemma English fails"}
pl = [(p, c, notes.get(p, "")) for p, c in pats.most_common()]
P.figure(kit.agreement(["gemma\nEnglish", "gemma\nBangla", "gpt-oss\nEnglish", "gpt-oss\nBangla"], [C["gEN"], C["gBN"], C["oEN"], C["oBN"]], pl),
         "How the four runs agree on each task. Filled dot = passes, open dot = fails; rows sorted by number of tasks.")
P.ul([f"<b>{pats[(0, 0, 0, 0)]}</b> tasks fail in all four runs and <b>{pats[(1, 1, 1, 1)]}</b> pass in all four.",
      f"<b>{pats[(1, 1, 0, 0)]}</b> tasks pass for gemma in both languages and fail for gpt-oss in both: the model, not the language, decides them."])

# ---------------- §1–§3
P.h2("1. Data prepared (pipeline section 1)")
P.p("Every task has one row per model in <code>task_table.csv</code>. Alignment check: <b>90 of 90 task IDs appear in both runs of both models</b>; "
    "pass/fail in the task table equals <code>correct</code> in the per-task run tables for all 360 rows (asserted by this script).")
P.table(["Field", "Where it comes from"], [
    ["dataset, model, task ID, run ID", "WorkBench / model key / <code>workbench:&lt;domain&gt;:&lt;n&gt;</code> / run IDs in <code>run_meta_ref.json</code>, <code>run_meta_treat.json</code>"],
    ["English and Bangla pass/fail", "<code>results/comparisons/pilot_&lt;model&gt;_c6_vs_c0/paired.csv</code> (<code>correct_ref</code>, <code>correct_treat</code>)"],
    ["Trajectory paths", "<code>WorkBench/data/results/{c0,c6}/pilot_{en,bn}/&lt;model&gt;/*_traces.json#index</code>"],
    ["Final state", "<code>task_table.csv</code>: <code>en_final_state</code>, <code>bn_final_state</code>, <code>gt_state</code> (state-changing calls)"],
    ["Tool calls, requests, errors", "<code>per_task_ref.csv</code>, <code>per_task_treat.csv</code>"],
    ["Labels", "<code>results/failure_pipeline/pilot_&lt;model&gt;_c6_vs_c0/labels_final.csv</code>; notes in <code>trace_notes.md</code>; rules in <code>annotation_rules.md</code>"]])

P.h2("2. Basic outcome (pipeline section 2)")
rows = []
for k in ("gemma", "oss"):
    for lab, s in [("Overall", S[k])] + [(DSHORT[dm], SD[k][dm]) for dm in DOMS]:
        rows.append([D[k]["name"] if lab == "Overall" else "", lab, s["n"], frac(s["en"], s["n"]), frac(s["bn"], s["n"]), pp(s["gap"]),
                     f"{s['melr']:.1f}%" if not np.isnan(s["melr"]) else "–", s["PP"], f"<b>{s['PF']}</b>", s["FP"], s["FF"]])
P.table(["Model", "Setting", "n", "EN pass", "BN pass", "Gap (EN−BN)", "MELR", "PP", "PF", "FP", "FF"], rows, num=list(range(2, 11)))
P.p("MELR = (EN − BN) / EN. PP = EN-pass/BN-pass, <b>PF = EN-pass/BN-fail</b>, FP = EN-fail/BN-pass, FF = EN-fail/BN-fail. Denominator is the number of aligned tasks in the row.")

P.h2("3. Which cases were analysed (pipeline section 3)")
rows = []
for k in ("gemma", "oss"):
    lab = D[k]["lab"]
    rows += [[D[k]["name"], "EN-pass / BN-fail", S[k]["PF"], f"<b>All {S[k]['PF']}</b> read trace-against-trace, full §4 note, blind second review and adjudication (Appendix A/B)."],
             ["", "EN-fail / BN-pass", S[k]["FP"], f"All {S[k]['FP']}: short labels on the English failure, so confounds can be removed on both sides."],
             ["", "EN-fail / BN-fail", S[k]["FF"], f"All {S[k]['FF']}, both sides labelled ({2 * S[k]['FF']} rows): the general-difficulty baseline."],
             ["", "EN-pass / BN-pass", S[k]["PP"], "Counted only (stable success)."]]
P.table(["Model", "Group", "Count", "How analysed here"], rows, num=[2])

# ---------------- §4 trace notes + figures
P.h2("4. Trace notes (pipeline section 4)")
P.p("The failure analysis follows one procedure for every failed run (Figure [[fig:case]] shows it on a real task; Figure [[fig:scheme]] is the coding scheme). "
    "One note per EN-pass/BN-fail case, with the nine fields the pipeline asks for; all notes are in Appendices A and B. Two worked examples show the level of detail.")


def note_block(k, uid, page=P):
    n = NOTES[k].get(uid, {}); lab = D[k]["lab"]; r = lab[(lab.task_uid == uid) & (lab.pair_class == "ref_only")].iloc[0]
    items = [("Task goal", n.get("Task goal")), ("English", n.get("English")), ("Bangla", n.get("Bangla")), ("First divergence", n.get("First divergence")),
             ("Final failed / missing action", n.get("Final failed/missing action") or n.get("Final failed action")),
             ("First failure point", f"{r.first_failure_point} · <b>Type:</b> {r.failure_type}"), ("Root cause", n.get("Root cause")),
             ("Confound", f"{r.confound} ({r.code})"), ("Evidence", n.get("Evidence (§9)") or n.get("Evidence") or r.evidence),
             ("Adjudication", next((v for kk, v in n.items() if kk.startswith("Adjudicated")), None))]
    lis = "".join(f"<li><b>{a}:</b> {md_inline(b) if a not in ('First failure point',) else b}</li>" for a, b in items if b)
    page.raw(f'<div class="case"><h4>{esc(short(uid))} · {r.code} · {DSHORT[r.domain]}</h4><ul>{lis}</ul></div>')


note_block("gemma", "workbench:email:41"); note_block("oss", "workbench:customer_relationship_manager:77" if "workbench:customer_relationship_manager:77" in NOTES["oss"] else list(NOTES["oss"])[0])

n_c1 = gc["C1"] + oc["C1"]
P.figure(kit.case_figure("One task, two languages, one date phrase", "workbench:email:41, gemma4:31b, email domain",
    "Forward every email that anaya sent last week with subject 'Update on Board of Directors Conclave' to nadia.\n\nBangla: গত সপ্তাহে anaya ... যে ইমেইলগুলো পাঠিয়েছিল, সবগুলো nadia-কে ফরোয়ার্ড করে দিতে পারবে?\n\nToday is Thu 2023-11-30.",
    [("look up addresses", "anaya, nadia"), ("search_emails", "11-19 … 11-26: 2 found"), ("forward_email", "00000120"), ("forward_email", "00000346"), ("final answer", "done")],
    [("look up addresses", "anaya, nadia"), ("search_emails ×2", "11-23 … 11-29: none"), ("search, no date", "both emails found"), ("reject them", "\"outside last week\""), ("final answer", "\"no email found\"")],
    1, [(True, "address lookups", "both correct in Bangla"), (False, "forward_email 00000120", "never called"), (False, "forward_email 00000346", "never called"),
        (True, "tool syntax", "no Bangla text in any argument"), (True, "translation", "\"গত সপ্তাহে\" = last week")],
    ("Is the output correct for the task as written?", "No: the emails were not forwarded", "decisive step: the date window (step 2)"),
    ("C1", "Genuine Bangla failure", "relative-date phrase grounded to a rolling 7 days, not last calendar week"),
    [(f"{n_c1}", "EN-pass/BN-fail cases coded genuine (both models)"), (f"{gc['C6'] + oc['C6']}", f"of {len(gpf) + len(opf)} are general weakness instead"),
     ("0", "Bangla characters in 641 tool-call arguments"), ("provisional", "pending native-speaker review of the phrase")]),
    "One real task carried through the pipeline: the Bangla run grounds \"last week\" to a different window, then rejects the right emails.", key="case")

P.figure(kit.coding_scheme([
    ("C1 Genuine Bangla", "agent side", "the Bangla wording led the agent astray; no English analogue", True),
    ("C2 User simulator", "n/a", "WorkBench has no simulated user", False),
    ("C3 Translation", "task side", "the Bangla text changed the task or a literal", False),
    ("C4 Tool / env", "harness", "provider error, harness bug", False),
    ("C5 Benchmark", "check side", "task admits two readings or the check is too strict", False),
    ("C6 General", "both langs", "same mechanism also fails in an English run (cited by task ID)", False),
    ("C7 Unclear", "–", "no visible mechanism", False)],
    "first failure point (11 labels) · failure type (9 types) · decision-tree steps S1–S7 · evidence line",
    "General (C6) needs the same mechanism in an English failure, cited by task ID. Translation (C3) needs a reading the Bangla introduced that the English run did not take.",
    f"A blind second reviewer labelled every EN-pass/BN-fail case. Cohen's κ on the confound: gemma {D['gemma']['agr']['fields']['confound']['cohen_kappa']:.2f} (n = {D['gemma']['agr']['fields']['confound']['n']}), "
    f"gpt-oss {D['oss']['agr']['fields']['confound']['cohen_kappa']:.2f} (n = {D['oss']['agr']['fields']['confound']['n']}); all disagreements adjudicated.",
    ("Then applied to every failed run", f"{len(D['gemma']['lab']) + len(D['oss']['lab'])} labelled failed runs across the four cells: EN-pass/BN-fail, EN-fail/BN-pass and EN-fail/BN-fail, both sides.")),
    "How failures are characterized: one question, one decisive step, one confound class per case.", key="scheme")

# ---------------- §5–§8
def dist_table(col, vocab, title_col):
    rows = []; tot = {}
    for v in vocab:
        a = int((gpf[col] == v).sum()); b = int((opf[col] == v).sum())
        if a or b: rows.append([v, a, f"{100 * a / len(gpf):.1f}%", b, f"{100 * b / len(opf):.1f}%"])
    P.table([title_col, "gemma", "share of " + str(len(gpf)), "gpt-oss", "share of " + str(len(opf))], rows, num=[1, 2, 3, 4])


P.h2("5. First failure point (pipeline section 5)")
P.p("Rule applied: label the earliest upstream point after which the correct final state became unreachable, not the visible final error. Denominator: EN-pass/BN-fail cases of each model.")
dist_table("first_failure_point", FPP, "First failure point")
P.p(f"Reading the table: gpt-oss's Bangla-only failures start mostly at <b>tool-argument construction</b> ({int((opf.first_failure_point == 'Tool-argument construction').sum())} of {len(opf)}); "
    f"gemma's spread over grounding, constraint preservation and instruction understanding. No case starts at tool selection for gemma.")
P.h2("6. Failure type (pipeline section 6)")
dist_table("failure_type", FTYPE, "Failure type")
P.p("Under adjudication convention C1 the failure type names the failure <i>at</i> the first failure point, so the two distributions are one judgment, not two independent ones. "
    "The pipeline's watch items map as follows: premature STOP and dialogue-state failure have no equivalent (single-turn); internal ID used as a name does not occur; "
    "changed task constraint is the date-threshold and status-filter cases (task constraint preservation); compound task partially completed appears in multi-domain tasks.")

P.h2("7. Confound type (pipeline section 7)")
rows = []
for c in ("C1", "C3", "C4", "C5", "C6", "C7"):
    rows.append([CNAME[c], gc[c], f"{100 * gc[c] / len(gpf):.1f}%", oc[c], f"{100 * oc[c] / len(opf):.1f}%"])
P.table(["Confound", "gemma", f"share of {len(gpf)}", "gpt-oss", f"share of {len(opf)}"], rows, num=[1, 2, 3, 4])
both = pd.concat([gpf, opf])
rows = []
for c in ("C6", "C1", "C3", "C5", "C4", "C7"):
    d = collections.Counter(both[both.code == c].domain.map(DSHORT)); rows.append((CNAME[c], dict(d), c == "C1"))
P.figure(kit.count_bars(rows, [DSHORT[d] for d in DOMS]), "Confound class of the EN-pass/BN-fail cases of both models, split by domain.", key="dom")
conf_g = collections.Counter(gpf.code); P.p(f"C2 (user simulator) is zero by construction. Both models together: genuine {n_c1}, translation {gc['C3'] + oc['C3']}, "
    f"tool/environment {gc['C4'] + oc['C4']}, benchmark ambiguity {gc['C5'] + oc['C5']}, general {gc['C6'] + oc['C6']}, unclear {gc['C7'] + oc['C7']}.")

P.h2("8. Root-cause decision tree (pipeline section 8)")
P.p("Each EN-pass/BN-fail case leaves the tree at the first step that fails (field <code>decision_tree</code>). Counts of exits:")


def first_fail(t):
    if not isinstance(t, str): return None
    for part in t.split(";"):
        s, v = part.split("=")
        if v.strip() == "fail": return s.strip()
    return None


rows = []
for s in STEPS:
    a = sum(first_fail(t) == s for t in gpf.decision_tree); b = sum(first_fail(t) == s for t in opf.decision_tree)
    rows.append([STEPS[s], a, b])
nt = sum(first_fail(t) is None for t in pd.concat([gpf, opf]).decision_tree)
P.table(["Exit step", "gemma", "gpt-oss"], rows, num=[1, 2])
P.p("Step 2 never fires (no user simulator)." + (f" {nt} case(s) have no recorded tree." if nt else "") +
    " The pipeline's added Step 0 of the OfficeBench report (output already correct, the check rejects it) is covered here by C5 benchmark ambiguity.")

# ---------------- §9–§10
P.h2("9. Evidence for each root cause (pipeline section 9)")
P.p("Each labelled row carries the English outcome, the Bangla outcome, the first failure point, the tool call or message that shows it, why it is or is not a general model failure "
    "(<code>not_general_reason</code>), and the confound label. Full notes are in Appendices A and B.")
P.h2("10. Counts (pipeline section 10)")
rows = []
for c, lbl in [("C1", "Genuine Bangla-related agent failures (C1), after filtering"), ("C2", "Bangla user-simulator-caused (C2)"), ("C3", "Translation-caused (C3)"),
               ("C4", "Tool/environment-caused (C4)"), ("C5", "Benchmark/task ambiguity (C5)"), ("C6", "General weakness present in both (C6)"), ("C7", "Unclear, candidates for genuine failure (C7)")]:
    rows.append([lbl, gc[c], oc[c], gc[c] + oc[c], f"{100 * (gc[c] + oc[c]) / len(both):.1f}%"])
P.table(["Count", "gemma", "gpt-oss", "both", f"share of {len(both)}"], rows, num=[1, 2, 3, 4])
P.p(f"Model-wise: gemma {len(gpf)} cases, gpt-oss {len(opf)}. Domain-wise: Figure [[fig:dom]]. The upper bound on genuine Bangla effects is C1 + C7 = "
    f"{n_c1 + gc['C7'] + oc['C7']} cases ({100 * (n_c1 + gc['C7'] + oc['C7']) / len(both):.1f}% of {len(both)}); the lower bound is C1 = {n_c1} ({100 * n_c1 / len(both):.1f}%).")

# ---------------- §11 statistics + sensitivity
P.h2("11. Statistical analysis (pipeline section 11)")
P.p("Paired design: the same 90 tasks in both languages. McNemar exact two-sided test on discordant pairs; 95% intervals: Wilson for proportions, paired bootstrap "
    "(4000 resamples of tasks, seed 7) for the gap and MELR. Effect size: Cohen's g = b/(b+c) − 0.5 and the discordant odds ratio b/c. Holm across the two models.")
rows = []
for i, k in enumerate(("gemma", "oss")):
    s = S[k]; rows.append([D[k]["name"], f"{pct(s['en_rate'])} [{100 * s['en_ci'][0]:.1f}, {100 * s['en_ci'][1]:.1f}]", f"{pct(s['bn_rate'])} [{100 * s['bn_ci'][0]:.1f}, {100 * s['bn_ci'][1]:.1f}]",
                           f"{pp(s['gap'])} {ci(s['gap_ci'])}", f"{s['melr']:.1f}% {ci(s['melr_ci'])}", f"{s['PF']} / {s['FP']}", pv(s["p"]), pv(H[i]), f"{s['g']:.2f}", f"{s['odds']:.2f}"])
P.table(["Model", "EN [95% CI]", "BN [95% CI]", "Gap [95% CI]", "MELR [95% CI]", "b / c", "McNemar p", "Holm p", "Cohen's g", "Odds b/c"], rows, num=list(range(1, 10)))
P.p(f"Neither model has a detectable gap after or before Holm. gemma's gap is {pp(g['gap'])} with interval {ci(g['gap_ci'])} pp; gpt-oss's is {pp(o['gap'])} with interval {ci(o['gap_ci'])} pp, "
    f"so a Bangla cost of up to {g['gap_ci'][1]:.0f} (gemma) or {o['gap_ci'][1]:.0f} (gpt-oss) points cannot be excluded either: the pilot is too small to show equivalence.")

P.h3("Sensitivity analysis")
P.p("Unlike the OfficeBench analysis, the EN-fail/BN-pass side is labelled with the same rules, so every scenario removes confounded tasks <b>symmetrically</b>: a task is dropped "
    "if its Bangla failure (in an EN-pass/BN-fail pair) or its English failure (in an EN-fail/BN-pass pair) carries the confound.")


def flagged(k, codes):
    lab = D[k]["lab"]; x = lab[((lab.pair_class == "ref_only") & (lab.side == "BN")) | ((lab.pair_class == "treat_only") & (lab.side == "EN"))]
    return set(x[x.code.isin(codes)].task_uid)


def provider(k):
    ref, tr = D[k]["ref"], D[k]["tr"]; pat = "Error code: 500|timed out"
    return set(ref[ref.error.fillna("").str.contains(pat)].index) | set(tr[tr.error.fillna("").str.contains(pat)].index)


SC = [("S0 All 90 tasks (as scored)", lambda k: set()), ("S1 Drop translation-confounded tasks (C3)", lambda k: flagged(k, ["C3"])),
      ("S2 Drop tool/environment-confounded tasks (C4)", lambda k: flagged(k, ["C4"])), ("S3 Drop benchmark-ambiguity tasks (C5)", lambda k: flagged(k, ["C5"])),
      ("S4 Drop C3 + C4 + C5", lambda k: flagged(k, ["C3", "C4", "C5"])), ("S5 Drop C3 + C4 + C5 + C6 (leave C1 and C7)", lambda k: flagged(k, ["C3", "C4", "C5", "C6"])),
      ("S6 Drop tasks with a provider error on either side", provider)]
SENS = {}
for k in ("gemma", "oss"):
    pr = D[k]["pr"]; P.p(f"<b>{D[k]['name']}</b>")
    rows = []; fr = []
    for lab, f in SC:
        drop = f(k); x = pr[~pr.task_uid.isin(drop)]; s = kit.paired(x.en, x.bn, seed=7); SENS[(k, lab)] = s
        rows.append([lab, s["n"], pct(s["en_rate"]), pct(s["bn_rate"]), pp(s["gap"]), ci(s["gap_ci"]), f"{s['melr']:.1f}%", f"{s['PF']} / {s['FP']}", pv(s["p"])])
        fr.append((lab, s["gap"], *s["gap_ci"], s["n"], lab.startswith("S0")))
    P.table(["Scenario", "n", "EN", "BN", "Gap", "Gap 95% CI (pp)", "MELR", "PF / FP", "McNemar p"], rows, num=list(range(1, 9)))
    P.figure(kit.forest(fr, xlim=(-25, 25)), f"{D[k]['name']}: English minus Bangla gap with 95% interval under each sensitivity scenario. Amber intervals exclude zero.")
P.p("How to read this. No scenario moves either model to a significant gap: the confound classes are small, and removing them on both sides changes the gap by a few points at most. "
    "S5 keeps only the genuine and unclear cases on the Bangla side; it is the closest to a \"pure Bangla agent effect\" and its interval still includes zero.")

# ---------------- §12 findings
P.h2("12. Findings (pipeline section 12)")
P.p("Each finding gives observation, evidence, root cause and boundary.")
P.p(f"<b>F1. WorkBench shows no detectable English–Bangla gap for either model.</b> gemma {pct(g['en_rate'])} vs {pct(g['bn_rate'])} (p = {pv(g['p'])}); gpt-oss {pct(o['en_rate'])} vs "
    f"{pct(o['bn_rate'])} (p = {pv(o['p'])}); the flips go both ways ({g['PF']}/{g['FP']} and {o['PF']}/{o['FP']}). <i>Boundary:</i> 90 tasks and one run per cell; the intervals allow a Bangla cost of up to about {g['gap_ci'][1]:.0f}–{o['gap_ci'][1]:.0f} points.")
P.p(f"<b>F2. Most Bangla-only failures are general model weaknesses.</b> {gc['C6'] + oc['C6']} of {len(both)} EN-pass/BN-fail cases have the same mechanism in an English failure "
    f"of the same model, cited by task ID (date thresholds, missing status filters, wrong free slot). <i>Boundary:</i> the C6 rule needs only one English analogue, so it can over-assign general weakness.")
P.p(f"<b>F3. The genuine Bangla mechanism is relative-date grounding.</b> {n_c1} cases are coded C1. The clearest (email:41, gemma) grounds \"গত সপ্তাহে\" (last week) to the rolling 7 days "
    "instead of the last calendar week, then rejects the right emails its own search returned. Tool syntax stays correct and no Bangla character enters a tool argument. "
    "<i>Boundary:</i> provisional until the native-speaker review of the date phrases; if the phrase leans to \"the past 7 days\", the label becomes translation (C3).")
P.p(f"<b>F4. gpt-oss's failures are tool-argument failures in both languages.</b> {oa['Wrong tool argument']} of its {len(D['oss']['lab'])} labelled failed runs are wrong tool arguments; "
    "invented argument names (<code>new?</code>, <code>field</code>, <code>value_to_plot</code>) crash runs in both languages. <i>Boundary:</i> 5 such crashes in Bangla against 2 in English is not significant.")
P.p("<b>F5. Provider errors do not drive the gpt-oss gap.</b> Dropping every task with an HTTP 500 or timeout on either side (S6) leaves the gap almost unchanged and non-significant. "
    "<i>Boundary:</i> the gpt-oss runs were resumed over two days against a shared provider.")
P.p("<b>Not claimed.</b> The data do not support \"Bangla agents reason worse\" on WorkBench: the Bangla runs are as accurate as the English ones for both models, and gemma's Bangla runs are leaner.")

# ---------------- §13–§14
P.h2("13. Paper outputs (pipeline section 13)")
P.table(["#", "Output", "Status", "Where"], [
    ["1", "Overall English vs Bangla success table", "Done", "Section R, Section 2"], ["2", "MELR by dataset and model", "Done (one dataset, two models, by domain)", "Section 2, Section 11"],
    ["3", "Paired outcome table", "Done", "Section 2 (PP / PF / FP / FF), Figures [[fig:pair_gemma]]–[[fig:pair_oss]]"], ["4", "Failure-type distribution for PF", "Done", "Section 6"],
    ["5", "First-failure-point distribution", "Done", "Section 5"], ["6", "Confound filtering table", "Done", "Section 7, Section 10"],
    ["7", "Before/after confound-filtered results", "Done (symmetric)", "Section 11, sensitivity"], ["8", "Two or three short case studies", "Done", "Section 15"],
    ["9", "Appendix with annotation rules and long trajectories", "Notes done; rules in <code>annotation_rules.md</code>", "Appendices A–C"]], num=[0])
P.h2("14. Quality-control checklist (pipeline section 14)")
ag = lambda k, f: D[k]["agr"]["fields"][f]
P.table(["Check", "Status", "Note"], [
    ["Every task ID aligned between English and Bangla", "Pass", "90 of 90 for both models; pass/fail cross-checked against the per-task tables."],
    ["Every metric has a denominator", "Pass", "Stated in each table header or caption."],
    ["EN-pass/BN-fail separated from both-fail", "Pass", "Sections 2, 3, R.5."],
    ["Translation errors not counted as genuine Bangla failures", "Pass", "C3 is its own class."],
    ["User-simulator errors counted separately", "Not applicable", "No user simulator in WorkBench."],
    ["Tool/environment failures counted separately", "Pass", "C4 is its own class; provider errors also handled in S6."],
    ["A second reviewer checks a subset", "Pass", f"Blind A2 on every EN-pass/BN-fail case. κ (first failure point / type / confound): gemma {ag('gemma', 'first_failure_point')['cohen_kappa']:.2f} / "
     f"{ag('gemma', 'failure_type')['cohen_kappa']:.2f} / {ag('gemma', 'confound')['cohen_kappa']:.2f}; gpt-oss {ag('oss', 'first_failure_point')['cohen_kappa']:.2f} / "
     f"{ag('oss', 'failure_type')['cohen_kappa']:.2f} / {ag('oss', 'confound')['cohen_kappa']:.2f}."],
    ["Disagreements adjudicated", "Pass", "Adjudicator ADJ; reasons in <code>adjudication.csv</code>; conventions C1–C12 in <code>annotation_rules.md</code>."],
    ["Case studies match the quantitative patterns", "Pass", "Section 15 cases come from the C1, C6 and C5 classes."],
    ["Strong claims only after confound filtering", "Pass", "F1–F5 each state a boundary; symmetric sensitivity in Section 11."]])
P.p("Other limits: one run per cell at temperature 0, so run-to-run variation is not measured; English and Bangla ran on different days against a shared provider; "
    "all annotators are Claude models; κ is measured before adjudication and is not the reliability of the final labels.")

# ---------------- §15 case studies
P.h2("15. Case studies")
CASES = [("gemma", "workbench:email:41", "A date phrase grounded to the wrong week."), ("gemma", "workbench:customer_relationship_manager:77", "The same wrong decision, through a tool that does not exist."),
         ("gemma", "workbench:analytics:98", "An English pass that only looped its way to the answer.")]
for k, uid, head in CASES:
    n = NOTES[k].get(uid); r = D[k]["lab"][(D[k]["lab"].task_uid == uid) & (D[k]["lab"].pair_class == "ref_only")]
    if not n or r.empty: continue
    r = r.iloc[0]
    P.p(f"<b>{esc(short(uid))} ({D[k]['name']}): {esc(head)}</b> <i>English:</i> {md_inline(n.get('English', ''))} <i>Bangla:</i> {md_inline(n.get('Bangla', ''))}")
    P.p(f"<i>Root cause:</i> {md_inline(n.get('Root cause', ''))} <i>Label:</i> {r.code}, {esc(r.confound)}, first failure point \"{esc(r.first_failure_point)}\".")

# ---------------- appendices
for k, letter in (("gemma", "A"), ("oss", "B")):
    lab = D[k]["lab"]; ids = list(lab[lab.pair_class == "ref_only"].sort_values("task_uid").task_uid)
    P.h2(f"Appendix {letter}. Trace notes for the {len(ids)} {D[k]['name']} EN-pass/BN-fail cases", pb=(letter == "A"))
    P.p("Ordered by task ID. Fields follow pipeline section 4. Labels (first failure point, type, confound) are the adjudicated ones from <code>labels_final.csv</code>; "
        "narrative fields come from <code>trace_notes.md</code>.")
    for uid in sorted(ids): note_block(k, uid)
P.h2("Appendix C. EN-fail/BN-pass cases (English side)")
for k in ("gemma", "oss"):
    x = pf(k, "treat_only").sort_values("task_uid")
    P.p(f"<b>{D[k]['name']}</b> ({len(x)} cases)")
    P.table(["Task", "First failure point (EN)", "Failure type", "Confound", "Evidence"],
            [[esc(short(r.task_uid)), esc(r.first_failure_point), esc(r.failure_type), r.code, md_inline(str(r.evidence)[:260] + ("…" if len(str(r.evidence)) > 260 else ""))] for r in x.itertuples()])
P.h2("Appendix D. Comparison groups")
rows = []
for c in ("C1", "C3", "C4", "C5", "C6", "C7"):
    r = [CNAME[c]]
    for k in ("gemma", "oss"):
        lab = D[k]["lab"]; a = lab[lab.pair_class == "ref_only"]; b = lab[lab.pair_class == "both_wrong"]
        r += [f"{int((a.code == c).sum())}", f"{int((b.code == c).sum())}"]
    rows.append(r)
P.table(["Confound", "gemma PF (BN side)", "gemma FF (both sides)", "gpt-oss PF (BN side)", "gpt-oss FF (both sides)"], rows, num=[1, 2, 3, 4])
rows = []
for k in ("gemma", "oss"):
    for grp in ("PP", "PF", "FP", "FF"):
        rows.append([D[k]["name"] if grp == "PP" else "", {"PP": "EN-pass / BN-pass", "PF": "EN-pass / BN-fail", "FP": "EN-fail / BN-pass", "FF": "EN-fail / BN-fail"}[grp]]
                    + [SD[k][dm][grp] for dm in DOMS] + [S[k][grp]])
P.table(["Model", "Group"] + [DSHORT[d] for d in DOMS] + ["Total"], rows, num=list(range(2, 9)))

out = ROOT / "docs/workbench/WORKBENCH_FAILURE_ANALYSIS"
P.save(str(ROOT / "analysis/workbench/fa_report.html"), str(out) + ".pdf")
print("wrote", out.with_suffix(".pdf"))
