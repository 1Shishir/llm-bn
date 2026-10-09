"""
Generate per-task readable traces + a token-count CSV from a tau2 results.json.

Usage:
    python make_traces.py <save_to_dir_name> [<save_to_dir_name> ...]
    # e.g. python make_traces.py en100_airline en100_retail

For each run dir under data/simulations/<name>/ it writes:
    data/simulations/<name>/traces/trace_<task_id>_trialN.txt   (THINK/ACT/RESULT)
    data/simulations/<name>/tokens.csv                          (per-task tokens+reward)
And appends every run to a combined data/simulations/ALL_tokens.csv
"""
import csv
import json
import os
import sys

SIM_ROOT = os.path.join("data", "simulations")


def msg_tokens(m):
    u = m.get("usage")
    if not u:
        return 0, 0
    return u.get("prompt_tokens", 0), u.get("completion_tokens", 0)


def render_task(sim):
    lines = []
    tid = sim.get("task_id")
    trial = sim.get("trial", 0)
    ri = sim.get("reward_info") or {}
    reward = ri.get("reward")
    lines.append(f"{'='*70}")
    lines.append(f"TASK {tid}  (trial {trial})   REWARD={reward}")
    # reward breakdown
    rb = ri.get("reward_breakdown") or {}
    if rb:
        lines.append("REWARD BREAKDOWN: " + json.dumps(rb, ensure_ascii=False))
    db = ri.get("db_check")
    if db is not None:
        lines.append(f"DB_CHECK: {json.dumps(db, ensure_ascii=False)[:300]}")
    cc = ri.get("communicate_checks")
    if cc is not None:
        lines.append(f"COMMUNICATE_CHECKS: {json.dumps(cc, ensure_ascii=False)[:400]}")
    nl = ri.get("nl_assertions")
    if nl is not None:
        lines.append(f"NL_ASSERTIONS: {json.dumps(nl, ensure_ascii=False)[:400]}")
    lines.append(f"TERMINATION: {sim.get('termination_reason')}")
    lines.append(f"DURATION_S: {sim.get('duration')}")
    lines.append(f"{'='*70}\n")

    p_tot = c_tot = 0
    step = 0
    for m in sim.get("messages", []):
        role = m.get("role")
        content = (m.get("content") or "").strip()
        tcs = m.get("tool_calls")
        if role == "user":
            lines.append(f"[USER] {content}\n")
        elif role == "assistant":
            step += 1
            p, c = msg_tokens(m)
            p_tot += p
            c_tot += c
            if content:
                lines.append(f"[THINK/SAY #{step}] (tok p={p} c={c}) {content}")
            if tcs:
                for tc in tcs:
                    name = tc.get("name") or (tc.get("function") or {}).get("name")
                    args = tc.get("arguments")
                    if args is None and tc.get("function"):
                        args = tc["function"].get("arguments")
                    lines.append(f"[ACT #{step}] {name}({json.dumps(args, ensure_ascii=False)})")
            lines.append("")
        elif role == "tool":
            res = content
            if len(res) > 1200:
                res = res[:1200] + " ...[truncated]"
            lines.append(f"[RESULT] {res}\n")

    lines.append(f"{'-'*70}")
    lines.append(f"TOKENS: prompt={p_tot} completion={c_tot} total={p_tot + c_tot}")
    return "\n".join(lines), tid, trial, reward, p_tot, c_tot


def process_run(name, combined_writer):
    run_dir = os.path.join(SIM_ROOT, name)
    rpath = os.path.join(run_dir, "results.json")
    if not os.path.exists(rpath):
        print(f"  !! no results.json in {run_dir}")
        return
    r = json.load(open(rpath, encoding="utf-8"))
    sims = r.get("simulations", [])
    tdir = os.path.join(run_dir, "traces")
    os.makedirs(tdir, exist_ok=True)
    rows = []
    for sim in sims:
        text, tid, trial, reward, p, c = render_task(sim)
        safe = "".join(ch if ch not in '<>:"/\\|?*[]' else "_" for ch in str(tid))
        safe = safe[:120]
        fn = os.path.join(tdir, f"trace_{safe}_t{trial}.txt")
        with open(fn, "w", encoding="utf-8") as f:
            f.write(text)
        rows.append((name, tid, trial, reward, p, c, p + c))
        combined_writer.writerow([name, tid, trial, reward, p, c, p + c])
    # per-run csv
    with open(os.path.join(run_dir, "tokens.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["run", "task_id", "trial", "reward", "prompt_tok", "completion_tok", "total_tok"])
        w.writerows(rows)
    n = len(rows)
    passed = sum(1 for x in rows if x[3] == 1.0)
    tp = sum(x[4] for x in rows)
    tc = sum(x[5] for x in rows)
    print(f"  {name}: {n} tasks, pass={passed}/{n} ({passed/n*100:.0f}%), "
          f"tokens prompt={tp} completion={tc} total={tp + tc}")
    return rows


def main():
    names = sys.argv[1:]
    if not names:
        print("usage: python make_traces.py <save_to_dir> [...]")
        sys.exit(1)
    combined_path = os.path.join(SIM_ROOT, "ALL_tokens.csv")
    with open(combined_path, "w", newline="", encoding="utf-8") as cf:
        cw = csv.writer(cf)
        cw.writerow(["run", "task_id", "trial", "reward", "prompt_tok", "completion_tok", "total_tok"])
        for name in names:
            process_run(name, cw)
    print(f"\nCombined CSV -> {combined_path}")


if __name__ == "__main__":
    main()
