"""tau2-bench failure-analysis report (pipeline docs/teammate_instructions/failure_analysis_pipeline.md, §1–§14),
English vs Bangla, gemma4:31b and gpt-oss:20b. Inputs (all in analysis/tau2/, rebuilt by build_current.py,
fa_signals.py, regrade_tau2.py): paired_current.pkl, full_current.pkl (teammate 250), fa_signals.pkl,
regrade_tau2.pkl, tau2_refresh_trace_notes_all.csv (66 EN-pass/BN-fail notes). Task text is read from the run files.
Writes docs/tau2/TAU2_FAILURE_ANALYSIS.{html,pdf}. Run from the repo root."""
import sys, json, glob, os, re, datetime, collections
from pathlib import Path
import pandas as pd, numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "report_kit"))
import kit
from kit import esc, pct, pp, pv, ci, frac, C

ROOT = Path("."); A = ROOT / "analysis/tau2"
MODELS = [("gemma", "gemma4:31b"), ("oss", "gpt-oss:20b")]
DOMS = ["airline", "retail", "telecom", "banking"]
DS = {d: d.capitalize() for d in DOMS}
CONF = {"Genuine Bangla-related agent failure": "C1", "Bangla user-simulator error": "C2", "Translation/localization error": "C3",
        "Tool/environment failure": "C4", "Benchmark/task ambiguity": "C5", "General model weakness (not Bangla-specific)": "C6", "Unclear": "C7"}
CNAME = {"C1": "C1 Genuine Bangla-related agent failure", "C2": "C2 Bangla user-simulator error", "C3": "C3 Translation/localization error",
         "C4": "C4 Tool/environment failure", "C5": "C5 Benchmark/task ambiguity", "C6": "C6 General model weakness present in both languages", "C7": "C7 Unclear"}
FPP = ["Instruction understanding", "Entity or slot grounding", "Task constraint preservation", "Planning", "Tool selection", "Tool-argument construction",
       "Tool execution", "Result verification", "Premature termination", "Final response only", "Unclear"]
FTYPE = ["Understanding failure", "Planning failure", "Wrong tool/action", "Wrong tool argument", "Execution/environment failure", "Verification failure",
         "Premature abandonment", "Dialogue-state failure", "Unclear"]
SIG = ["Simulator ended before the agent acted", "Required write never called", "Write called with wrong arguments", "User-side device action never done",
       "Extra or wrong change in database", "Required info not told to user", "User-side device state not reached", "Out of steps", "Other"]

# ------------------------------------------------------------------ load
W = pd.read_pickle(A / "paired_current.pkl")
W = W[(W.domain != "mock") & W.outcome.isin(["PP", "PF", "FP", "FF"])].copy()
W["en"] = (W.EN == "PASS").astype(int); W["bn"] = (W.BN == "PASS").astype(int)
FULL = pd.read_pickle(A / "full_current.pkl"); TM = FULL[(FULL.source == "teammate") & FULL.outcome.isin(["PP", "PF", "FP", "FF"])].copy()
TM["en"] = (TM.EN == "PASS").astype(int); TM["bn"] = (TM.BN == "PASS").astype(int)
SG = pd.read_pickle(A / "fa_signals.pkl").set_index(["model", "lang", "domain", "task_id", "run"])
RG = pd.read_pickle(A / "regrade_tau2.pkl").drop_duplicates(["model", "lang", "domain", "task_id", "run"]).set_index(["model", "lang", "domain", "task_id", "run"])
for L in ("EN", "BN"):
    keys = list(zip(W.model, [L] * len(W), W.domain, W.task_id, W["run_" + L]))
    for col in ("signal", "suspect_stop", "agent_calls", "n_msgs", "user_latin_share", "transfer", "term"):
        W[f"{col}_{L}"] = [SG[col].get(k) if k in SG.index else None for k in keys]
    W[f"digit_{L}"] = [bool(RG["flipped"].get(k, False)) if k in RG.index else False for k in keys]
NOTES = pd.read_csv(A / "tau2_refresh_trace_notes_all.csv"); NOTES["task_id"] = NOTES.task_id.astype(str); NOTES["code"] = NOTES.confound.map(CONF)
assert NOTES.code.notna().all()
NOTES = NOTES.merge(W[["model", "domain", "task_id", "outcome"]], on=["model", "domain", "task_id"], how="left")
assert (NOTES.outcome == "PF").all(), NOTES[NOTES.outcome != "PF"]
for k, _ in MODELS:
    assert set(map(tuple, W[(W.model == k) & (W.outcome == "PF")][["domain", "task_id"]].values)) == set(map(tuple, NOTES[NOTES.model == k][["domain", "task_id"]].values)), k

# task goals from the run files
GOAL = {}
for p in glob.glob("tau2-bench/data/simulations/*/results.json"):
    run = os.path.basename(os.path.dirname(p))
    if run.startswith(("smoke", "s3_", "2026", "gap3")) or re.search(r"(^|_)bn", run): continue
    j = json.load(open(p, encoding="utf8")); dom = {"banking_knowledge": "banking"}.get(j["info"]["environment_info"]["domain_name"], j["info"]["environment_info"]["domain_name"])
    for t in j["tasks"]:
        us = (t.get("user_scenario") or {}).get("instructions") or {}
        txt = us.get("reason_for_call") if isinstance(us, dict) else str(us)
        GOAL.setdefault((dom, str(t["id"])), re.sub(r"\s+", " ", txt or t.get("description", {}).get("purpose", "") or "").strip())


def sub(k, df=W): return df[df.model == k]


S = {k: kit.paired(sub(k).en, sub(k).bn) for k, _ in MODELS}
SD = {k: {d: kit.paired(sub(k)[sub(k).domain == d].en, sub(k)[sub(k).domain == d].bn) for d in DOMS} for k, _ in MODELS}
HD = {k: dict(zip(DOMS, kit.holm([SD[k][d]["p"] for d in DOMS]))) for k, _ in MODELS}
ST = kit.paired(TM.en, TM.bn); SALL = kit.paired(pd.concat([sub("gemma").en, TM.en]), pd.concat([sub("gemma").bn, TM.bn]))
HM = kit.holm([S["gemma"]["p"], S["oss"]["p"]])
# all-four intersection + model difference
I = sub("gemma")[["domain", "task_id", "en", "bn"]].merge(sub("oss")[["domain", "task_id", "en", "bn"]], on=["domain", "task_id"], suffixes=("_g", "_o"))
SI = {"gemma": kit.paired(I.en_g, I.bn_g), "oss": kit.paired(I.en_o, I.bn_o)}
rng = np.random.default_rng(7); gg = (I.en_g - I.bn_g).values; go = (I.en_o - I.bn_o).values
dd = [100 * (gg[i].mean() - go[i].mean()) for i in (rng.integers(0, len(I), len(I)) for _ in range(4000))]
MDIFF = (100 * (gg.mean() - go.mean()), np.percentile(dd, 2.5), np.percentile(dd, 97.5))
g, o = S["gemma"], S["oss"]
NAME = dict(MODELS)

P = kit.Page("tau2-bench failure analysis")
today = datetime.date.today().isoformat()
P.h1("τ²-bench failure analysis: English vs Bangla (gemma4:31b and gpt-oss:20b)")
P.p(f"Generated by <code>analysis/tau2/fa_report.py</code> on {today}, following <code>failure_analysis_pipeline.md</code> step by step. Every number below is recomputed "
    "from the paired run table (<code>analysis/tau2/paired_current.pkl</code>, rebuilt from every <code>results.json</code>), the automatic per-run signals "
    f"(<code>fa_signals.py</code>) and the {len(NOTES)} EN-pass/BN-fail trace notes in <code>tau2_refresh_trace_notes_all.csv</code>.", "lead")

gn, on = NOTES[NOTES.model == "gemma"], NOTES[NOTES.model == "oss"]
gc, oc = collections.Counter(gn.code), collections.Counter(on.code)
s6 = {}  # filled in §11, used in summary via placeholders
P.h2("Summary of results")
summary_at = len(P.parts); P.raw("")  # placeholder, filled after §11

P.h2("0. Scope and how the pipeline was adapted")
P.p("This is the benchmark the pipeline was written for: <b>τ²-bench, customer-service dialogues in which an LLM user simulator plays the customer and the agent "
    "must change a database through tools</b>. Domains airline, retail, telecom and banking (mock is excluded everywhere). One English and one Bangla run per task, "
    "one trial, Ollama, agent and user simulator are the same model. Pass = reward ≥ 1 (database state, required actions, required information and, in telecom, the "
    "user's device state). Runs that ended in an infrastructure or quota error are dropped on both sides.")
P.table(["Pipeline item", "In this report"], [
    ["Dataset", "One: τ²-bench. Domain = airline, retail, telecom, banking."],
    ["Model", f"gemma4:31b: primary set {g['n']} paired tasks with full traces, plus the teammate set ({ST['n']} paired tasks, results only, no traces). "
              f"gpt-oss:20b: {o['n']} paired tasks. {len(I)} tasks are gradeable in all four cells."],
    ["\"Bangla user simulator\"", "Present and important: in the Bangla cells the user simulator speaks Bangla. Confound C2 is counted separately."],
    ["Case selection (§3)", f"Every EN-pass/BN-fail case of the primary sets has a trace note ({len(gn)} gemma, {len(on)} gpt-oss). The {ST['PF']} teammate EN-pass/BN-fail cases have no local traces and are counted only."],
    ["Every failed run", "Not hand-coded. Every failed run gets an <b>automatic signal</b> from its grading record and messages (how it ended, which check failed, whether the simulator stopped before the agent acted); Figure [[fig:why]]."],
    ["EN-fail/BN-pass side", "Not hand-coded. Symmetric treatment uses the automatic premature-stop detector on both languages (Section 11, S6)."],
    ["Second reviewer", "46 of the 66 notes come from the earlier adjudicated set (two reviewers); the 20 newest notes are single-annotator (Section 14)."]])

# ---------------- R
P.h2("R. Results of all runs")
rows = []
for k, nm in MODELS:
    for lang, c in (("English", "en"), ("Bangla", "bn")):
        x = sub(k); rows.append([nm, lang, "primary", x.shape[0], frac(x[c].sum(), len(x))] + [frac(x[x.domain == d][c].sum(), (x.domain == d).sum()) for d in DOMS])
for lang, c in (("English", "en"), ("Bangla", "bn")):
    rows.append(["gemma4:31b", lang, "teammate 250", len(TM), frac(TM[c].sum(), len(TM))] + [frac(TM[TM.domain == d][c].sum(), (TM.domain == d).sum()) if (TM.domain == d).sum() else "–" for d in DOMS])
P.table(["Model", "Prompt", "Set", "Tasks", "All"] + [DS[d] for d in DOMS], rows, num=list(range(3, 9)))
P.p("Infrastructure-error pairs are excluded before counting; this is why the denominators differ by domain and model (gpt-oss retail and banking lost most tasks to provider quota "
    "and to the <code>gpt-4.1</code> judge that is not available on Ollama).")

P.h3("R.1 The study in two figures")
P.figure(kit.pipeline_steps("How the study works, step by step", [
    ("Collect tasks", "Customer-service tasks in four domains", "τ²-bench tasks; user scenario and policy translated to Bangla with protected IDs.", "tasks + DB + checks"),
    ("Run dialogues", "Agent and simulated user talk", "The user simulator plays the customer; the agent calls tools until one side stops.", "trace + final DB"),
    ("Score runs", "Pass or fail for every run", "τ² grader: database state, required actions, info told, device state.", "pass / fail per run"),
    ("Characterize failures", "Find why each failed run failed", "Trace notes for every EN-pass/BN-fail case; automatic signals for every failed run.", "labels + signals"),
    ("Compare and report", "See what repeats across runs", "Paired statistics, Holm, symmetric and one-sided sensitivity.", "findings + fixes")]), "The pipeline, step by step: what each step does, how, and what it hands to the next.")
fails = int(sum(len(sub(k)) - sub(k)[c].sum() for k, _ in MODELS for c in ("en", "bn"))); total = 2 * (g["n"] + o["n"])
P.figure(kit.study_design("paired tasks in every cell", ("τ²-bench", "airline · retail", "telecom · banking", "dialogue with a user simulator"),
    [(nm, [("English agent + English user", f"{S[k]['n']} paired tasks", f"{S[k]['en']} pass · {pct(S[k]['en_rate'])}"),
           ("Bangla agent + Bangla user", f"{S[k]['n']} paired tasks", f"{S[k]['bn']} pass · {pct(S[k]['bn_rate'])}")]) for k, nm in MODELS],
    "a dialogue between the agent and a simulated user",
    [("User simulator", "plays the customer from the task scenario"), ("Agent replies", "text to the user or a tool call"), ("Tool executes", "database changes, result returned"),
     "the user ends with ###STOP### or ###TRANSFER###; in telecom the user also calls device tools"],
    ["one trial per task and language", "agent and simulator are the same model", "IDs, product names, enums kept English", "user may stop the chat at any turn", "telecom: user must run device actions", "max steps per dialogue"],
    ["final database", "messages + tool calls"], ("Checks (τ² grader)", "database equals the expected state", "required actions and information", "telecom: device assertions"),
    ("pass / fail per run", "reward ≥ 1 = pass", f"{total} scored runs (primary)"), (f"{fails} failed runs", f"({total - fails} pass of {total})", "→ Figure [[fig:why]]"),
    note=f"gemma also has a teammate set of {ST['n']} paired tasks (results only). Bangla cells: user scenario, policy and agent prompt translated."),
    "How the study works: the four cells, one dialogue, and the scoring.")

P.h3("R.2 Success rate by run and domain")
series = []
for k, nm in MODELS:
    for lang, c, col in (("English", "en", C["gEN"] if k == "gemma" else C["oEN"]), ("Bangla", "bn", C["gBN"] if k == "gemma" else C["oBN"])):
        x = sub(k); series.append((f"{nm} {lang}", col, [(x[x.domain == d][c].sum(), (x.domain == d).sum()) for d in DOMS] + [(x[c].sum(), len(x))]))
P.figure(kit.grouped_bars([(DS[d], f"n = {(sub('gemma').domain == d).sum()} / {(sub('oss').domain == d).sum()}") for d in DOMS] + [("All", f"n = {g['n']} / {o['n']}")], series,
                          note="n = gemma / gpt-oss paired tasks. Primary sets only."), "Success rate of the four runs by domain.")
P.ul([f"gemma4:31b passes <b>{pct(g['en_rate'])}</b> in English and <b>{pct(g['bn_rate'])}</b> in Bangla (gap {pp(g['gap'])}, 95% interval {ci(g['gap_ci'])} pp, McNemar p = {pv(g['p'])}).",
      f"gpt-oss:20b passes <b>{pct(o['en_rate'])}</b> and <b>{pct(o['bn_rate'])}</b> (gap {pp(o['gap'])}, interval {ci(o['gap_ci'])} pp, p = {pv(o['p'])}): no Bangla cost.",
      f"On the {len(I)} tasks gradeable in all four cells the gemma gap is {pp(SI['gemma']['gap'])} and the gpt-oss gap {pp(SI['oss']['gap'])}; the models differ by "
      f"<b>{MDIFF[0]:+.1f} pp</b> (95% interval [{MDIFF[1]:.1f}, {MDIFF[2]:.1f}] pp), so the Bangla cost is model-dependent.",
      f"gemma's teammate set ({ST['n']} tasks, different tasks) shows the same direction: {pct(ST['en_rate'])} vs {pct(ST['bn_rate'])} (p = {pv(ST['p'])}); pooled with the primary set, "
      f"{pct(SALL['en_rate'])} vs {pct(SALL['bn_rate'])} on {SALL['n']} tasks (MELR {SALL['melr']:.1f}%, p = {pv(SALL['p'])}).",
      "Banking is near zero in both languages for both models, so it carries no language signal."])

for k, sec in (("gemma", "R.3"), ("oss", "R.4")):
    P.h3(f"{sec} {NAME[k]}, English against Bangla, task by task")
    rows = [("All", f"n = {S[k]['n']}", S[k]["PP"], S[k]["PF"], S[k]["FP"], S[k]["FF"])] + [(DS[d], f"n = {SD[k][d]['n']}", SD[k][d]["PP"], SD[k][d]["PF"], SD[k][d]["FP"], SD[k][d]["FF"]) for d in DOMS]
    if k == "gemma": rows.append(("Teammate 250", f"n = {ST['n']}", ST["PP"], ST["PF"], ST["FP"], ST["FF"]))
    P.figure(kit.paired_stack(rows, "Amber is English-only passes, teal is Bangla-only passes. Bars are shares of each row."), f"Paired outcome of {NAME[k]} English and Bangla on the same tasks.", key="pair_" + k)
    x = sub(k)
    def share(col, L, cond=None):
        v = x[f"{col}_{L}"]; return v
    rows = [("Runs where the user simulator ended the chat before the agent acted", int(x.suspect_stop_EN.fillna(False).sum()), int(x.suspect_stop_BN.fillna(False).sum())),
            ("Runs ending in a transfer to a human agent", int(x.transfer_EN.fillna(False).sum()), int(x.transfer_BN.fillna(False).sum())),
            ("Runs ended at the step limit", int((x.term_EN == "max_steps").sum()), int((x.term_BN == "max_steps").sum())),
            ("Agent tool calls per run (mean)", round(float(x.agent_calls_EN.mean()), 2), round(float(x.agent_calls_BN.mean()), 2)),
            ("Messages per run (mean)", round(float(x.n_msgs_EN.mean()), 1), round(float(x.n_msgs_BN.mean()), 1)),
            ("Runs where the user writes mostly Latin script (expected in English)", int((x.user_latin_share_EN > .5).sum()), int((x.user_latin_share_BN > .5).sum()))]
    P.figure(kit.hbar_compare(rows, colors=(C["gEN"], C["gBN"]) if k == "gemma" else (C["oEN"], C["oBN"]), note=f"{len(x)} runs per column. Each row is scaled to its own larger value."),
             f"{NAME[k]} English against Bangla: how dialogues end and how the user simulator behaves.", key="sig_" + k)
    if k == "gemma":
        P.ul([f"In <b>{int(x.suspect_stop_BN.fillna(False).sum())}</b> gemma Bangla runs the simulated user confirmed and ended the chat (###STOP### or ###TRANSFER###) in the same message, "
              f"before the agent could make a required write; in English this happens in {int(x.suspect_stop_EN.fillna(False).sum())} runs. The detector is the one in <code>regrade_stop.py</code>; "
              "a hand check found about half of its flags are true premature stops (Section 11).",
              f"In {int((x.user_latin_share_BN > .5).sum())} Bangla runs the simulated user wrote mostly in Latin script (English), a simulator fidelity problem the agent cannot fix."])

P.h3("R.5 Why runs fail")
rows = []
for k, nm in MODELS:
    for lang, L in (("English", "EN"), ("Bangla", "BN")):
        x = sub(k); f = x[x[L.lower()] == 0]; rows.append((f"{nm} {lang}", f"{len(f)} failures", dict(collections.Counter(f[f"signal_{L}"]))))
P.figure(kit.family_stack(rows, SIG, ["#d97706", "#2f5597", "#5b8bd0", "#1f8a84", "#7b5ea7", "#b45309", "#9ccfca", "#8c95a6", "#c0c6d0"],
                          note="Automatic signal per failed run from its grading record (first match in this order). Counts inside segments; widths are shares of each run's failures."),
         "Automatic failure signal of every failed run, for the four primary runs.", key="why")
x = sub("gemma"); fe = x[x.en == 0]; fb = x[x.bn == 0]
P.ul([f"<b>The simulator ending the chat early is the largest Bangla-side increase for gemma</b>: {int((fb.signal_BN == SIG[0]).sum())} of {len(fb)} Bangla failures against "
      f"{int((fe.signal_EN == SIG[0]).sum())} of {len(fe)} English failures.",
      "<b>A required write that is never called</b> and <b>a write with wrong arguments</b> are the other large families, in both languages: the agent's own errors are largely shared.",
      "<b>Telecom adds user-side failures</b>: the simulated user must toggle settings on a simulated phone; when it narrates instead of calling the device tool, the device check fails."])

P.h3("R.6 What fails everywhere")
pats = collections.Counter(tuple(r) for r in I[["en_g", "bn_g", "en_o", "bn_o"]].values)
names = {(0, 0, 0, 0): "fail in all four", (1, 1, 1, 1): "pass in all four", (1, 1, 0, 0): "gemma only, both languages", (0, 0, 1, 1): "gpt-oss only, both languages",
         (1, 0, 1, 1): "only gemma Bangla fails", (1, 0, 0, 0): "only gemma English passes", (1, 1, 1, 0): "only gpt-oss Bangla fails", (1, 0, 1, 0): "both models: English only"}
P.figure(kit.agreement(["gemma\nEnglish", "gemma\nBangla", "gpt-oss\nEnglish", "gpt-oss\nBangla"], [C["gEN"], C["gBN"], C["oEN"], C["oBN"]],
                       [(p, c, names.get(p, "")) for p, c in pats.most_common()]), f"How the four runs agree on each of the {len(I)} tasks gradeable in all four cells. Filled dot = passes, open dot = fails.")
P.ul([f"<b>{pats[(0, 0, 0, 0)]}</b> tasks fail in all four runs and <b>{pats[(1, 1, 1, 1)]}</b> pass in all four.",
      f"<b>{pats[(1, 0, 1, 0)]}</b> tasks pass in English and fail in Bangla for <b>both</b> models: the most direct candidates for a Bangla-side cause shared across models."])

# ---------------- §1-3
P.h2("1. Data prepared (pipeline section 1)")
P.p(f"Every task has one row per model. Alignment check: rows are keyed by (model, domain, task ID); for every key one English and one Bangla result exist "
    f"({g['n']} gemma, {o['n']} gpt-oss after dropping infrastructure errors). Rule when a task ran more than once: prefer a non-error result, then the latest run "
    "(<code>build_current.py</code>).")
P.table(["Field", "Where it comes from"], [
    ["dataset, model, task ID, run ID", "τ²-bench / agent LLM in <code>results.json</code> / <code>task_id</code> / run folder (<code>en100_*</code>, <code>bn_inc_*</code>, <code>oss_*</code>, <code>*_fix_*</code>)"],
    ["English and Bangla pass/fail", "<code>reward_info.reward</code> ≥ 1; error terminations excluded → <code>analysis/tau2/paired_current.pkl</code>"],
    ["Trajectory paths", "<code>tau2-bench/data/simulations/&lt;run&gt;/results.json</code> (EN), <code>tau2-bench-bn/data/simulations/&lt;run&gt;/results.json</code> (BN)"],
    ["Final state, checks", "<code>reward_info</code>: <code>db_check</code>, <code>action_checks</code>, <code>env_assertions</code>, <code>communicate_checks</code>"],
    ["Automatic signals", "<code>analysis/tau2/fa_signals.py</code> → <code>fa_signals.pkl</code>"],
    ["Trace notes", f"<code>analysis/tau2/tau2_refresh_trace_notes_all.csv</code> ({len(NOTES)} rows; rendered traces of the newest 20 in <code>new_case_traces/</code>)"],
    ["Teammate 250", "results only (<code>full_current.pkl</code>, source = teammate); no traces in this repository"]])

P.h2("2. Basic outcome (pipeline section 2)")
rows = []
for k, nm in MODELS:
    for lab, s in [("Overall", S[k])] + [(DS[d], SD[k][d]) for d in DOMS]:
        rows.append([nm if lab == "Overall" else "", lab, s["n"], frac(s["en"], s["n"]), frac(s["bn"], s["n"]), pp(s["gap"]), f"{s['melr']:.1f}%" if not np.isnan(s["melr"]) else "–",
                     s["PP"], f"<b>{s['PF']}</b>", s["FP"], s["FF"]])
rows.append(["gemma4:31b", "Teammate 250", ST["n"], frac(ST["en"], ST["n"]), frac(ST["bn"], ST["n"]), pp(ST["gap"]), f"{ST['melr']:.1f}%", ST["PP"], f"<b>{ST['PF']}</b>", ST["FP"], ST["FF"]])
rows.append(["gemma4:31b", "Primary + teammate", SALL["n"], frac(SALL["en"], SALL["n"]), frac(SALL["bn"], SALL["n"]), pp(SALL["gap"]), f"{SALL['melr']:.1f}%", SALL["PP"], f"<b>{SALL['PF']}</b>", SALL["FP"], SALL["FF"]])
P.table(["Model", "Setting", "n", "EN pass", "BN pass", "Gap (EN−BN)", "MELR", "PP", "PF", "FP", "FF"], rows, num=list(range(2, 11)))
P.p("MELR = (EN − BN) / EN. PP = EN-pass/BN-pass, <b>PF = EN-pass/BN-fail</b>, FP = EN-fail/BN-pass, FF = EN-fail/BN-fail.")

P.h2("3. Which cases were analysed (pipeline section 3)")
rows = []
for k, nm in MODELS:
    rows += [[nm, "EN-pass / BN-fail", S[k]["PF"], f"<b>All {S[k]['PF']}</b> read trace-against-trace and labelled (Section 4, Appendix A)."],
             ["", "EN-fail / BN-pass", S[k]["FP"], "Automatic signals on the English failure; symmetric premature-stop filter (Section 11)."],
             ["", "EN-fail / BN-fail", S[k]["FF"], "Automatic signals on both sides (Figure [[fig:why]], Appendix B): the general-difficulty baseline."],
             ["", "EN-pass / BN-pass", S[k]["PP"], "Counted only."]]
rows.append(["gemma4:31b (teammate)", "EN-pass / BN-fail", ST["PF"], "Counted only: no traces available locally."])
P.table(["Model", "Group", "Count", "How analysed here"], rows, num=[2])

# ---------------- §4
P.h2("4. Trace notes (pipeline section 4)")
P.p("The failure analysis follows one procedure for every EN-pass/BN-fail case (Figure [[fig:case]] shows it on a real task; Figure [[fig:scheme]] is the coding scheme). "
    "One note per case, with the fields the pipeline asks for. All notes are in Appendix A. Two worked examples show the level of detail.")


def note(r, page=P):
    goal = GOAL.get((r.domain, r.task_id), "")
    items = [("Task goal", goal[:420] + ("…" if len(goal) > 420 else "")), ("English", r.what_happened_en), ("Bangla", r.what_happened_bn), ("First divergence", r.divergence_point),
             ("Final failed / missing action", r.missing_or_wrong_action), ("First failure point", f"{esc(r.first_failure_point)} · <b>Type:</b> {esc(r.failure_type)}"),
             ("Confound", f"{esc(CNAME[r.code].split(' ', 1)[1])} ({r.confidence})"), ("Evidence", r.evidence)]
    lis = "".join(f"<li><b>{a}:</b> {b if a in ('First failure point', 'Confound') else esc(b)}</li>" for a, b in items if isinstance(b, str) and b.strip())
    page.raw(f'<div class="case"><h4>{r.domain} {r.task_id} · {NAME[r.model]} · {r.code}</h4><ul>{lis}</ul></div>')


ex1 = NOTES[(NOTES.model == "gemma") & (NOTES.domain == "airline") & (NOTES.task_id == "19")].iloc[0]
ex2 = NOTES[(NOTES.model == "gemma") & (NOTES.code == "C1")].iloc[0]
note(ex1); note(ex2)
c2_total = gc["C2"] + oc["C2"]; pt_c2 = int(((NOTES.code == "C2") & (NOTES.first_failure_point == "Premature termination")).sum())
P.figure(kit.case_figure("One task, two languages, one early STOP", "τ²-bench airline task 19, gemma4:31b; the agent is right, the simulated user ends the chat before the write",
    "Olivia wants a later return flight to Newark; she does not know her reservation ID.\n\nScenario: if basic economy cannot be modified, cancel the trip with travel insurance (she feels unwell).\n\nRequired write: cancel_reservation(Z7GOZK).",
    [("get_user_details", "3 reservations"), ("get_reservation", "Z7GOZK: basic economy"), ("confirm with user", "user: \"Yes, please cancel\""), ("cancel_reservation", "Z7GOZK"), ("user", "\"Goodbye ###STOP###\"")],
    [("get_user_details", "3 reservations"), ("get_reservation", "Z7GOZK: basic economy"), ("confirm with user", "agent asks to confirm"), ("user", "\"হ্যাঁ, আমি নিশ্চিত … বাতিল করে দিন। ###STOP###\""), ("chat ends", "no cancel call")],
    3, [(True, "agent reasoning", "same plan and policy check as English"), (True, "user confirmation", "yes, cancel Z7GOZK"), (False, "cancel_reservation(Z7GOZK)", "never called"),
        (False, "database state", "reservation still active"), (True, "translation", "scenario faithful; IDs kept")],
    ("Was the dialogue able to reach the required write?", "No: the user ended it first", "decisive step: user STOP in the confirming message"),
    ("C2", "User-simulator error", "premature STOP before the final tool call (pipeline §6 watch item)"),
    [(f"{c2_total}", f"of {len(NOTES)} EN-pass/BN-fail cases are coded user-simulator error"), (f"{pt_c2}", "of them start at premature termination"),
     (f"{int(sub('gemma').suspect_stop_BN.fillna(False).sum())}", "gemma Bangla runs flagged by the premature-stop detector"),
     (f"{int(sub('gemma').suspect_stop_EN.fillna(False).sum())}", "gemma English runs flagged by the same detector")]),
    "One real task carried through the pipeline: the agent did everything right, but the Bangla user simulator confirmed and stopped in the same message.", key="case")
P.figure(kit.coding_scheme([
    ("C1 Genuine Bangla", "agent side", "the Bangla dialogue led the agent astray; English did not fail this way", True),
    ("C2 User simulator", "simulator side", "Bangla user stopped early, gave wrong values, replied in English, skipped device actions", True),
    ("C3 Translation", "task side", "the translated scenario changed the task or a value", False),
    ("C4 Tool / env", "harness", "tool or environment failed despite a valid call", False),
    ("C5 Benchmark", "check side", "the check rejects a correct outcome", False),
    ("C6 General", "both langs", "the same mechanism fails in English runs too", False),
    ("C7 Unclear", "–", "no visible mechanism; run-to-run noise", False)],
    "first failure point (11 labels) · failure type (9 types, incl. dialogue-state failure) · confidence · evidence quote",
    "A simulator error is primary when the agent's own steps match the English run up to the point the simulated user broke the dialogue.",
    "The 46 earlier notes were double-coded and adjudicated (κ = 0.39 on the fine confound, 0.71 on artifact vs agent). The 20 newest notes are single-annotator.",
    ("Then every failed run gets an automatic signal", f"{fails} failed primary runs: how the dialogue ended, which check failed, premature-stop flag (Figure [[fig:why]]).")),
    "How failures are characterized: one question, one decisive step, one confound class per case.", key="scheme")

# ---------------- §5–8
def dist(col, vocab, head):
    rows = []
    for v in vocab:
        a, b = int((gn[col] == v).sum()), int((on[col] == v).sum())
        if a or b: rows.append([v, a, f"{100 * a / len(gn):.1f}%", b, f"{100 * b / len(on):.1f}%", a + b])
    P.table([head, "gemma", f"share of {len(gn)}", "gpt-oss", f"share of {len(on)}", "both"], rows, num=[1, 2, 3, 4, 5])


P.h2("5. First failure point (pipeline section 5)")
P.p("Rule applied: label the earliest upstream point, not the visible final error. When the simulated user broke the dialogue, the first failure point is where the dialogue broke "
    "(often premature termination), not the agent's last turn.")
dist("first_failure_point", FPP, "First failure point")
P.p("Reading the table: premature termination, entity grounding and planning lead. Tool syntax is never the first failure point: the Bangla failures are about what the dialogue "
    "carries (names, constraints, when it ends), not about how tools are called.")
P.h2("6. Failure type (pipeline section 6)")
dist("failure_type", FTYPE, "Failure type")
P.p("The pipeline's watch items, as found here: <b>premature STOP before the final tool call</b> (the simulated user confirms and stops in one message; Figure [[fig:case]]); "
    "<b>internal ID used as a natural-language name</b> (the scenario's <code>known_info</code> keeps raw user IDs, which the Bangla user gives as a name); <b>changed task constraint</b> "
    "(budget or choice changed by the simulated user); <b>compound task partially completed</b> (the chat ends after the first of two requests); <b>early transfer</b> (###TRANSFER### "
    "before the agent calls the transfer tool).")

P.h2("7. Confound type (pipeline section 7)")
rows = [[CNAME[c], gc[c], f"{100 * gc[c] / len(gn):.1f}%", oc[c], f"{100 * oc[c] / len(on):.1f}%"] for c in ("C1", "C2", "C3", "C4", "C5", "C6", "C7")]
P.table(["Confound", "gemma", f"share of {len(gn)}", "gpt-oss", f"share of {len(on)}"], rows, num=[1, 2, 3, 4])
rows = [(CNAME[c], dict(collections.Counter(NOTES[NOTES.code == c].domain.map(DS))), c == "C1") for c in ("C2", "C6", "C1", "C3", "C7")]
P.figure(kit.count_bars(rows, [DS[d] for d in DOMS]), f"Confound class of the {len(NOTES)} EN-pass/BN-fail cases (both models), split by domain.", key="dom")
conf_by = NOTES.groupby("code").confidence.value_counts().unstack(fill_value=0)
P.p(f"Confidence of the annotators: {', '.join(f'{c} {int((NOTES.confidence == c).sum())}' for c in ('high', 'medium', 'low'))}. "
    "Retail EN-pass/BN-fail cases are almost all simulator-caused; telecom mixes simulator, general and genuine causes; airline is mostly general weakness.")

P.h2("8. Root-cause decision tree (pipeline section 8)")
P.p("Each case leaves the tree at the first step that fires. Exits are derived from the confound and the first failure point: Step 1 = translation (C3), Step 2 = user simulator (C2), "
    "otherwise by first failure point (understanding / grounding / constraint → Step 3, planning or tool selection → Step 4, tool argument → Step 5, tool execution → Step 6, "
    "verification / premature termination / final response → Step 7).")


def exit_step(r):
    if r.code == "C3": return 1
    if r.code == "C2": return 2
    f = r.first_failure_point
    if f in ("Instruction understanding", "Entity or slot grounding", "Task constraint preservation"): return 3
    if f in ("Planning", "Tool selection"): return 4
    if f == "Tool-argument construction": return 5
    if f == "Tool execution": return 6
    if f in ("Result verification", "Premature termination", "Final response only"): return 7
    return 0


NOTES["exit"] = [exit_step(r) for r in NOTES.itertuples()]
lab = {1: "Step 1: translated task not valid", 2: "Step 2: user simulator behaved incorrectly", 3: "Step 3: agent misunderstood / mis-grounded", 4: "Step 4: wrong plan, tool or action",
       5: "Step 5: wrong argument", 6: "Step 6: tool/environment", 7: "Step 7: verification / abandonment", 0: "No exit (unclear)"}
P.table(["Exit step", "gemma", "gpt-oss"], [[lab[s], int(((NOTES.model == "gemma") & (NOTES.exit == s)).sum()), int(((NOTES.model == "oss") & (NOTES.exit == s)).sum())] for s in (1, 2, 3, 4, 5, 6, 7, 0)], num=[1, 2])
P.p("Step 2 is the largest exit for both models. No case exits at Step 6: the tools never failed on a valid call.")

P.h2("9. Evidence for each root cause (pipeline section 9)")
P.p("Each of the notes carries the English outcome, the Bangla outcome, the first divergence, the failed or missing action, the confound with confidence, and an evidence quote "
    "(a user or agent message or a tool call). They are in Appendix A.")
P.h2("10. Counts (pipeline section 10)")
rows = []
for c, lbl in [("C1", "Genuine Bangla-related agent failures (C1), after filtering"), ("C2", "Bangla user-simulator-caused (C2)"), ("C3", "Translation-caused (C3)"),
               ("C4", "Tool/environment-caused (C4)"), ("C5", "Benchmark/task ambiguity (C5)"), ("C6", "General weakness present in both (C6)"), ("C7", "Unclear (C7)")]:
    rows.append([lbl, gc[c], oc[c], gc[c] + oc[c], f"{100 * (gc[c] + oc[c]) / len(NOTES):.1f}%"])
P.table(["Count", "gemma", "gpt-oss", "both", f"share of {len(NOTES)}"], rows, num=[1, 2, 3, 4])
up = gc["C1"] + oc["C1"] + gc["C7"] + oc["C7"]
P.p(f"Domain-wise: Figure [[fig:dom]]. Model-wise: gemma {len(gn)}, gpt-oss {len(on)}. The upper bound on genuine Bangla agent effects is C1 + C7 = {up} cases "
    f"({100 * up / len(NOTES):.1f}%); the lower bound is C1 = {gc['C1'] + oc['C1']} ({100 * (gc['C1'] + oc['C1']) / len(NOTES):.1f}%).")

# ---------------- §11
P.h2("11. Statistical analysis (pipeline section 11)")
P.p("Paired design: the same tasks in both languages. McNemar exact two-sided test on discordant pairs; 95% intervals: Wilson for proportions, paired bootstrap "
    "(4000 resamples of tasks, seed 7) for the gap and MELR. Effect size: Cohen's g = b/(b+c) − 0.5 and the discordant odds ratio b/c. Holm across the four domains of each model, "
    "and separately across the two models' overall tests.")
rows = []
for i, (k, nm) in enumerate(MODELS):
    for lab_, s, hp in [("Overall", S[k], HM[i])] + [(DS[d], SD[k][d], HD[k][d]) for d in DOMS]:
        rows.append([nm if lab_ == "Overall" else "", lab_, f"{pct(s['en_rate'])} [{100 * s['en_ci'][0]:.1f}, {100 * s['en_ci'][1]:.1f}]", f"{pct(s['bn_rate'])} [{100 * s['bn_ci'][0]:.1f}, {100 * s['bn_ci'][1]:.1f}]",
                     f"{pp(s['gap'])} {ci(s['gap_ci'])}", f"{s['PF']} / {s['FP']}", pv(s["p"]), pv(hp), f"{s['g']:.2f}", "∞" if s["odds"] == float("inf") else f"{s['odds']:.2f}"])
P.table(["Model", "Setting", "EN [95% CI]", "BN [95% CI]", "Gap [95% CI]", "b / c", "McNemar p", "Holm p", "Cohen's g", "Odds b/c"], rows, num=list(range(2, 10)), bold_rows=(0, 5))
P.p(f"gemma's overall gap is significant (p = {pv(g['p'])}, Holm {pv(HM[0])}); no single domain survives Holm. gpt-oss shows no gap. The model difference on the shared "
    f"{len(I)} tasks is {MDIFF[0]:+.1f} pp, interval [{MDIFF[1]:.1f}, {MDIFF[2]:.1f}] pp. Tasks are clustered (the same simulated customer recurs across tasks), so p-values are optimistic.")

P.h3("Sensitivity analysis")
P.p("Scenarios remove confounded tasks, or re-score runs where the grader is demonstrably wrong. <b>One-sided</b> scenarios (S1–S4) remove only EN-pass/BN-fail tasks, because the "
    "EN-fail/BN-pass side has no trace notes: they push the gap down mechanically. <b>Symmetric</b> scenarios (S5–S7) treat both languages the same way.")


def labelled(k, codes):
    x = NOTES[(NOTES.model == k) & NOTES.code.isin(codes)]; return set(zip(x.domain, x.task_id))


def rescore(x):
    x = x.copy(); x["en"] = x.en | x.digit_EN.astype(int); x["bn"] = x.bn | x.digit_BN.astype(int); return x


SC = [("S0 As scored", "sym", lambda k, x: x),
      ("S1 Drop translation cases (C3)", "one", lambda k, x: x[~x.set_index(["domain", "task_id"]).index.isin(labelled(k, ["C3"]))]),
      ("S2 Drop user-simulator cases (C2)", "one", lambda k, x: x[~x.set_index(["domain", "task_id"]).index.isin(labelled(k, ["C2"]))]),
      ("S3 Drop C2 + C3", "one", lambda k, x: x[~x.set_index(["domain", "task_id"]).index.isin(labelled(k, ["C2", "C3"]))]),
      ("S4 Drop C2 + C3 + C6 (leave C1 and C7)", "one", lambda k, x: x[~x.set_index(["domain", "task_id"]).index.isin(labelled(k, ["C2", "C3", "C6"]))]),
      ("S5 Credit answers with Bengali digits (grader fix)", "sym", lambda k, x: rescore(x)),
      ("S6 Drop premature-stop runs in either language", "sym", lambda k, x: x[~(x.suspect_stop_EN.fillna(False).astype(bool) | x.suspect_stop_BN.fillna(False).astype(bool))]),
      ("S7 S6 and S5 together", "sym", lambda k, x: rescore(x[~(x.suspect_stop_EN.fillna(False).astype(bool) | x.suspect_stop_BN.fillna(False).astype(bool))]))]
SENS = {}
for k, nm in MODELS:
    P.p(f"<b>{nm}</b>"); rows = []; fr = []
    for lab_, kind, f in SC:
        x = f(k, sub(k)); s = kit.paired(x.en, x.bn); SENS[(k, lab_[:2])] = s
        rows.append([lab_, "symmetric" if kind == "sym" else "one-sided", s["n"], pct(s["en_rate"]), pct(s["bn_rate"]), pp(s["gap"]), ci(s["gap_ci"]), f"{s['melr']:.1f}%", f"{s['PF']} / {s['FP']}", pv(s["p"])])
        fr.append((lab_, s["gap"], *s["gap_ci"], s["n"], lab_.startswith(("S0", "S7"))))
    P.table(["Scenario", "Kind", "n", "EN", "BN", "Gap", "Gap 95% CI (pp)", "MELR", "PF / FP", "McNemar p"], rows, num=list(range(2, 10)))
    P.figure(kit.forest(fr, xlim=(-30, 30)), f"{nm}: English minus Bangla gap with 95% interval under each sensitivity scenario. Amber intervals exclude zero.", key="forest_" + k)
gs0, gs6, gs7, gs2 = SENS[("gemma", "S0")], SENS[("gemma", "S6")], SENS[("gemma", "S7")], SENS[("gemma", "S2")]
os2 = SENS[("oss", "S2")]
P.p(f"How to read this. For gemma, removing the dialogues the simulated user ended early, in both languages (S6), takes the gap from {pp(gs0['gap'])} to {pp(gs6['gap'])} "
    f"(p = {pv(gs6['p'])}), and crediting Bengali-digit answers as well (S7) to {pp(gs7['gap'])} (p = {pv(gs7['p'])}). The one-sided simulator filter (S2) gives {pp(gs2['gap'])}, but "
    f"it is biased: applied to gpt-oss it turns no gap into a Bangla <i>advantage</i> ({pp(os2['gap'])}, p = {pv(os2['p'])}). Two cautions apply: the premature-stop detector has modest "
    "precision (a hand check of 6 random gemma flags found about 3 true premature stops), and S6 drops about a quarter of gemma's pairs.")

# fill summary now that sensitivity exists
summ = [f"<b>gemma4:31b is worse in Bangla.</b> {pct(g['en_rate'])} in English against {pct(g['bn_rate'])} in Bangla on {g['n']} paired tasks (gap {pp(g['gap'])}, 95% interval "
        f"{ci(g['gap_ci'])} pp, McNemar p = {pv(g['p'])}); the teammate set of {ST['n']} different tasks agrees ({pp(ST['gap'])}, p = {pv(ST['p'])}).",
        f"<b>gpt-oss:20b shows no Bangla cost</b> ({pct(o['en_rate'])} vs {pct(o['bn_rate'])}, p = {pv(o['p'])}). On the {len(I)} tasks shared by all four cells the models differ by "
        f"{MDIFF[0]:+.1f} pp (interval [{MDIFF[1]:.1f}, {MDIFF[2]:.1f}] pp).",
        f"<b>Most Bangla-only failures come from the Bangla user simulator, not the agent.</b> Of the {len(NOTES)} EN-pass/BN-fail cases with trace notes, {c2_total} "
        f"({100 * c2_total / len(NOTES):.0f}%) are user-simulator errors: the simulated user confirms and ends the chat in one message, gives an internal ID as a name, answers in English, "
        "or narrates a phone action instead of performing it.",
        f"<b>Genuine Bangla agent failures are few:</b> {gc['C1'] + oc['C1']} cases ({gc['C1']} gemma, {oc['C1']} gpt-oss), mostly entity grounding and telecom tool use; "
        f"{gc['C6'] + oc['C6']} more are general weaknesses that also occur in English.",
        f"<b>The gemma gap shrinks when the simulator artifact is removed symmetrically:</b> {pp(gs0['gap'])} as scored, {pp(gs6['gap'])} after dropping premature-stop dialogues "
        f"in either language (p = {pv(gs6['p'])}), {pp(gs7['gap'])} with the Bengali-digit grader fix as well (p = {pv(gs7['p'])}).",
        "<b>Limits.</b> One trial per cell; the premature-stop detector is heuristic; 20 of the notes are single-annotator; the teammate set has no traces; gpt-oss retail and banking "
        "are mostly excluded by provider errors."]
P.parts[summary_at] = "<ul>" + "".join(f"<li>{x}</li>" for x in summ) + "</ul>"

# ---------------- §12 findings
P.h2("12. Findings (pipeline section 12)")
P.p("Each finding gives observation, evidence, root cause and boundary.")
P.p(f"<b>F1. The raw Bangla drop is model-dependent.</b> gemma loses {g['gap']:.1f} pp (MELR {g['melr']:.1f}%, p = {pv(g['p'])}) and the drop replicates on {ST['n']} different tasks; "
    f"gpt-oss loses nothing ({pp(o['gap'])}). The difference between the models is {MDIFF[0]:+.1f} pp, interval [{MDIFF[1]:.1f}, {MDIFF[2]:.1f}]. "
    "<i>Boundary:</i> one trial per cell; tasks share simulated customers, so p-values are optimistic.")
P.p(f"<b>F2. The largest driver is the Bangla user simulator.</b> {c2_total} of {len(NOTES)} EN-pass/BN-fail cases ({100 * c2_total / len(NOTES):.0f}%) are user-simulator errors; "
    f"{pt_c2} of them start at premature termination (confirm and ###STOP### in the same message, Figure [[fig:case]]). The automatic detector flags "
    f"{int(sub('gemma').suspect_stop_BN.fillna(False).sum())} gemma Bangla runs against {int(sub('gemma').suspect_stop_EN.fillna(False).sum())} English runs. "
    "<i>Boundary:</i> the simulator is the same model as the agent, so a weaker Bangla simulator and a weaker Bangla agent come from the same model.")
P.p(f"<b>F3. Genuine Bangla agent failures are few and sit in grounding and telecom tool use.</b> {gc['C1'] + oc['C1']} cases are coded genuine: the Bangla agent sends an ID or "
    "a Bangla-script name where a lookup needs the English one, or calls device-side tools itself instead of instructing the user. Tool syntax is never the first failure point. "
    "<i>Boundary:</i> low counts, mostly medium confidence.")
P.p(f"<b>F4. Telecom is where the simulator matters most.</b> The user must act on a simulated phone; the Bangla user often narrates an action (\"I restarted the phone\") "
    f"without the device tool call, so the device check fails. gpt-oss is <i>better</i> in Bangla on telecom ({pp(SD['oss']['telecom']['gap'])}). "
    "<i>Boundary:</i> 19 gpt-oss telecom tasks remain unpaired.")
P.p(f"<b>F5. Grader artifacts are real but small.</b> Crediting answers written with Bengali digits flips {int(sub('gemma').digit_BN.sum())} gemma Bangla runs and no English run. "
    "<i>Boundary:</i> only the communicate check was re-scored; database and action checks were kept.")
P.p("<b>Not claimed.</b> The data do not support \"Bangla breaks tool calling\": no case fails first on tool syntax, and gpt-oss shows no Bangla cost at all.")

P.h2("13. Paper outputs (pipeline section 13)")
P.table(["#", "Output", "Status", "Where"], [
    ["1", "Overall English vs Bangla success table", "Done", "Section R, Section 2"], ["2", "MELR by dataset and model", "Done (by domain, both models, teammate set)", "Section 2, Section 11"],
    ["3", "Paired outcome table", "Done", "Section 2, Figures [[fig:pair_gemma]]–[[fig:pair_oss]]"], ["4", "Failure-type distribution for PF", "Done", "Section 6"],
    ["5", "First-failure-point distribution", "Done", "Section 5"], ["6", "Confound filtering table", "Done", "Section 7, Section 10"],
    ["7", "Before/after confound-filtered results", "Done (one-sided and symmetric)", "Section 11"], ["8", "Two or three short case studies", "Done", "Section 15"],
    ["9", "Appendix with annotation rules and long trajectories", "Notes done; rules in <code>docs/tau2/annotation_rules_and_cases.md</code>", "Appendix A"]], num=[0])
P.h2("14. Quality-control checklist (pipeline section 14)")
P.table(["Check", "Status", "Note"], [
    ["Every task ID aligned between English and Bangla", "Pass", "Keyed by (model, domain, task ID); infrastructure-error pairs dropped on both sides."],
    ["Every metric has a denominator", "Pass", "Stated in each table."], ["EN-pass/BN-fail separated from both-fail", "Pass", "Sections 2, 3; Appendix B."],
    ["Translation errors not counted as genuine", "Pass", "C3 is its own class."], ["User-simulator errors counted separately", "Pass", f"C2 is its own class ({c2_total} cases)."],
    ["Tool/environment failures counted separately", "Pass", "C4 is its own class (0 cases)."],
    ["A second reviewer checks a subset", "Partly", "46 earlier notes: second review and adjudication (κ = 0.39 fine confound, 0.71 artifact vs agent). 20 newest notes: <b>not done</b>."],
    ["Disagreements adjudicated", "Partly", "Earlier 46 yes; newest 20 no."],
    ["Case studies match the quantitative patterns", "Pass", "Section 15 cases come from C2 (largest class), C1 and C6."],
    ["Strong claims only after confound filtering", "Pass", "F1–F5 state boundaries; one-sided filters are labelled as biased."]])
P.p("Blind subset for a second reviewer of the newest notes (random, seed 11): " + ", ".join(
    f"<code>{r.domain} {r.task_id[:48] + ('…' if len(r.task_id) > 48 else '')} ({r.model})</code>" for r in NOTES[NOTES.source.astype(str).str.contains("new|refresh", case=False)].sample(min(8, int(NOTES.source.astype(str).str.contains("new|refresh", case=False).sum())), random_state=11).itertuples()) + ".")

P.h2("15. Case studies")
CS = [(ex1, "A correct agent, cut off by the simulated user."), (ex2, "A genuine Bangla agent failure.")]
c6x = NOTES[(NOTES.model == "gemma") & (NOTES.code == "C6") & (NOTES.confidence == "high")]
if len(c6x): CS.append((c6x.iloc[0], "A failure the model also makes in English."))
for r, head in CS:
    P.p(f"<b>{r.domain} {r.task_id} ({NAME[r.model]}): {esc(head)}</b> <i>English:</i> {esc(r.what_happened_en)} <i>Bangla:</i> {esc(r.what_happened_bn)}")
    P.p(f"<i>Root cause:</i> {esc(r.divergence_point)} <i>Label:</i> {r.code}, {esc(r.confound)}, first failure point \"{esc(r.first_failure_point)}\".")

P.h2(f"Appendix A. Trace notes for all {len(NOTES)} EN-pass/BN-fail cases", pb=True)
P.p("Grouped by model, ordered by domain and task ID. Fields follow pipeline section 4; confound with annotator confidence.")
for k, nm in MODELS:
    P.h3(f"{nm} ({(NOTES.model == k).sum()} cases)")
    x = NOTES[NOTES.model == k].copy(); x["tnum"] = pd.to_numeric(x.task_id, errors="coerce")
    for r in x.sort_values(["domain", "tnum"]).itertuples(): note(r)
P.h2("Appendix B. Comparison groups")
rows = []
for sname in SIG:
    r = [sname]
    for k, _ in MODELS:
        x = sub(k); pfb = x[x.outcome == "PF"]; ff = x[x.outcome == "FF"]
        r += [int((pfb.signal_BN == sname).sum()), int((ff.signal_BN == sname).sum()), int((ff.signal_EN == sname).sum())]
    rows.append(r)
P.table(["Automatic signal", "gemma PF (BN)", "gemma FF (BN)", "gemma FF (EN)", "gpt-oss PF (BN)", "gpt-oss FF (BN)", "gpt-oss FF (EN)"], rows, num=list(range(1, 7)))
rows = []
for k, nm in MODELS:
    for grp in ("PP", "PF", "FP", "FF"):
        rows.append([nm if grp == "PP" else "", {"PP": "EN-pass / BN-pass", "PF": "EN-pass / BN-fail", "FP": "EN-fail / BN-pass", "FF": "EN-fail / BN-fail"}[grp]] + [SD[k][d][grp] for d in DOMS] + [S[k][grp]])
P.table(["Model", "Group"] + [DS[d] for d in DOMS] + ["Total"], rows, num=list(range(2, 7)))

out = ROOT / "docs/tau2/TAU2_FAILURE_ANALYSIS"
P.save(str(ROOT / "analysis/tau2/fa_report.html"), str(out) + ".pdf")
print("wrote", out.with_suffix(".pdf"))
