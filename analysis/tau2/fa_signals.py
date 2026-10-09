"""Automatic per-run outcome signals for every gradeable tau2 run (pipeline §3/§10 support).
For each run: how it ended, which grading component failed, whether a required write was never called or called
with wrong arguments, whether the user simulator stopped/transferred before the agent acted (same detector as
regrade_stop.py), whether the Bangla user simulator wrote mostly Latin script, and whether normalising Bengali
digits would flip the communicate check (regrade_tau2.py Fix 1). Writes fa_signals.pkl / .csv.
Run from the repo root: python analysis/tau2/fa_signals.py"""
import json, glob, os, re, pandas as pd

R = "."; O = f"{R}/analysis/tau2"
BD = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")


def norm(t): return t.translate(BD).lower().replace(",", "")


def latin_share(txt):
    letters = [c for c in txt if c.isalpha()]
    if not letters: return None
    return sum(c.isascii() for c in letters) / len(letters)


rows = []
for root in ("tau2-bench", "tau2-bench-bn"):
    for p in glob.glob(f"{R}/{root}/data/simulations/*/results.json"):
        run = os.path.basename(os.path.dirname(p))
        if run.startswith(("smoke", "bn_smoke", "s3_", "2026")): continue
        j = json.load(open(p, encoding="utf8")); agent = (j["info"].get("agent_info") or {}).get("llm", "")
        model = "gemma" if "gemma" in agent else "oss" if "gpt-oss" in agent else None
        if not model: continue
        dom = j["info"]["environment_info"]["domain_name"]; dom = {"banking_knowledge": "banking"}.get(dom, dom)
        lang = "BN" if re.search(r"(^|_)bn", run) else "EN"
        tasks = {str(t["id"]): t for t in j["tasks"]}
        for s in j["simulations"]:
            ri = s.get("reward_info") or {}; term = str(s.get("termination_reason"))
            if "error" in term.lower() or ri.get("reward") is None: continue
            ms = s.get("messages") or []
            t = tasks.get(str(s["task_id"]), {}); ec = t.get("evaluation_criteria") or {}
            called = {(tc.get("name") or "") for m in ms if m["role"] in ("assistant", "user") for tc in (m.get("tool_calls") or [])}
            agent_calls = sum(len(m.get("tool_calls") or []) for m in ms if m["role"] == "assistant")
            checks = ri.get("action_checks") or []
            unmet = [a for a in checks if not a.get("action_match")]
            w_never = [a for a in unmet if a.get("tool_type", "write") != "read" and (a.get("action") or {}).get("name") not in called]
            w_wrong = [a for a in unmet if a.get("tool_type", "write") != "read" and (a.get("action") or {}).get("name") in called]
            r_unmet = [a for a in unmet if a.get("tool_type") == "read"]
            u_never = [a for a in w_never if (a.get("action") or {}).get("requestor") == "user"]
            env = ri.get("env_assertions") or []; env_fail = sum(1 for e in env if not e.get("met"))
            db = (ri.get("db_check") or {}).get("db_match")
            # communicate check (and digit-normalised version)
            infos = ec.get("communicate_info") or []
            amsg = [m.get("content") or "" for m in ms if m["role"] == "assistant"]
            comm_fail = [i for i in infos if not any(i.lower() in a.lower().replace(",", "") for a in amsg)]
            comm_fail_norm = [i for i in infos if not any(norm(i) in norm(a) for a in amsg)]
            # premature stop detector (as regrade_stop.py)
            last_agent = next((m for m in ms[::-1] if m["role"] == "assistant"), None)
            textonly = bool(last_agent) and not last_agent.get("tool_calls")
            askq = textonly and "?" in (last_agent.get("content") or "")[-300:]
            ulast = next((m for m in ms[::-1] if m["role"] == "user"), None)
            ucont = (ulast.get("content") or "") if ulast else ""
            short = bool(ulast) and len(ucont) < 250
            stop = term == "user_stop"
            suspect = bool(stop and ri["reward"] < 1 and w_never and askq and short)
            utext = " ".join((m.get("content") or "") for m in ms if m["role"] == "user")
            ls = latin_share(re.sub(r"###\w+###", "", utext))
            rows.append(dict(model=model, lang=lang, domain=dom, task_id=str(s["task_id"]), run=run, reward=ri["reward"],
                             term=term, n_msgs=len(ms), agent_calls=agent_calls, w_never=len(w_never), u_never=len(u_never), w_wrong=len(w_wrong),
                             r_unmet=len(r_unmet), env_fail=env_fail, db_match=db, comm_fail=len(comm_fail),
                             comm_fail_norm=len(comm_fail_norm), suspect_stop=suspect,
                             transfer="###TRANSFER###" in ucont, user_latin_share=ls))
d = pd.DataFrame(rows).drop_duplicates(["model", "lang", "domain", "task_id", "run"])


def family(r):
    """One automatic signal per FAILED run, first match wins (most upstream first)."""
    if r.reward >= 1: return "pass"
    if r.term == "max_steps": return "Out of steps"
    if r.suspect_stop: return "Simulator ended before the agent acted"
    if r.env_fail and not r.w_never and not r.w_wrong: return "User-side device state not reached"
    if r.w_never and r.u_never == r.w_never: return "User-side device action never done"
    if r.w_never: return "Required write never called"
    if r.w_wrong: return "Write called with wrong arguments"
    if r.comm_fail: return "Required info not told to user"
    if r.db_match is False: return "Extra or wrong change in database"
    return "Other"


d["signal"] = [family(r) for r in d.itertuples()]
d.to_pickle(f"{O}/fa_signals.pkl"); d.to_csv(f"{O}/fa_signals.csv", index=False, encoding="utf-8-sig")
print(d[d.reward < 1].groupby(["model", "lang", "signal"]).size().unstack(0).unstack(0).fillna(0).astype(int))
