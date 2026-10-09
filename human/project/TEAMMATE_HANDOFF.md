# τ²-bench Bangla-vs-English — Teammate Run Pack (250 NEW tasks)

**Give this whole file to Claude Code and say: "Do everything in this file, step by step."**
Claude Code should execute each step in order, create the embedded scripts verbatim, run them, and stop to tell the human when an API key or a manual check is needed.

---

## 0. What this is and why it must match exactly

We are measuring whether an LLM agent (**gemma4:31b via Ollama**) behaves differently in **Bangla vs English** on τ²-bench. One teammate already ran a paired **250 English + 250 Bangla** set. You will run **250 brand-new tasks** (not overlapping theirs) in **both English and Bangla**, in the **identical format**, so the two datasets pool into one larger study (500 EN + 500 BN).

**Everything below is chosen so your output matches theirs. Do not change:** the model id, the grading mode, the translation rules, the 3 Bangla "levers", the log format, or the directory layout. Only the **task IDs** differ (yours are new).

Your 250 (multi-domain, non-overlapping with the first run):

| Domain | Count | How selected |
|---|---|---|
| retail | 49 | the base-split retail tasks the first run did **not** use (base order, index 65–113) |
| banking_knowledge | 57 | banking tasks after the first run's 40 (file order, index 40–96) |
| telecom | 144 | 20 unused base telecom + 124 from the full telecom set (non-overlapping) |
| **Total** | **250** | |

(airline and mock base splits are fully exhausted by the first run, so they contribute 0.)

**Exactly which task IDs (pinned, verifiable).** You do not need the first run's files — the set is fully reproducible from the clean v1.0.1 repo by this rule, and the selector script in step 2a **enforces** it and prints a checksum you must match:

| Domain | Selection rule (on v1.0.1 data) | Task IDs | Expected checksum (sha256-16) |
|---|---|---|---|
| retail | base-ordered tasks, index **65–113** | the 49 ids `"65"`…`"113"` | `26dc924ad079b05f` |
| banking_knowledge | tasks.json order, index **40–96** | `task_046` … (57 ids) | `8fce1b58aa54b95b` |
| telecom | base-ordered index **94–113** (20) **+** first **124** non-base ids | 144 ids (long strings) | `b902e81ab34058e2` |
| **combined 250** | | | **`c91414085d7ba273`** |

If the combined checksum your repo produces is **not** `c91414085d7ba273`, the task data drifted (wrong version) — **stop and tell the human** rather than running a mismatched set.

---

## 1. Environment setup

### 1.0 Prerequisites (install if missing)
- **git**, **Python 3.12+**, and a **bash** shell (on Windows use **Git Bash**; the `.sh` scripts below need bash, not PowerShell/cmd).
- **uv** (the package manager this project uses). Install:
  ```bash
  curl -LsSf https://astral.sh/uv/install.sh | sh     # macOS/Linux/Git-Bash
  # Windows PowerShell alt: irm https://astral.sh/uv/install.ps1 | iex
  ```
- Run every command below from inside the `tau2-bench` folder.

```bash
# 1a. Clone the benchmark AND pin the exact version the first run used (v1.0.1).
#     This guarantees tasks.json / split_tasks.json are byte-identical, so the
#     task selection below resolves to the SAME task IDs. Do not skip the checkout.
git clone https://github.com/sierra-research/tau2-bench.git
cd tau2-bench
git checkout v1.0.1 || git checkout tags/v1.0.1 || echo "If v1.0.1 tag is gone, use the latest 1.0.x; the checksum guard in step 3 will catch any task-data drift."

# 1b. Install (uv is the project's package manager)
uv sync --extra knowledge      # 'knowledge' extra is required for the banking_knowledge domain
uv pip install rank_bm25       # banking uses offline BM25 retrieval
uv run tau2 check-data         # sanity: verifies the data files load
```

### 1c. API key / endpoint (.env)
Create `tau2-bench/.env` with **Ollama** credentials. **Ask the human for the Ollama API key** — do not invent one.

```
OPENAI_API_KEY=<ASK THE HUMAN FOR THE OLLAMA KEY>
OPENAI_API_BASE=https://ollama.com/v1
OPENAI_BASE_URL=https://ollama.com/v1
```

> The model is called through LiteLLM as `openai/gemma4:31b` with the base pointed at Ollama. You will see repeated log lines `This model isn't mapped yet ... gemma4:31b`. **That is harmless** — it is only a dollar-cost lookup; token usage is still recorded. Ignore it.
>
> If runs fail with `monthly usage limit` / `RateLimitError`, the Ollama account is out of quota — stop and ask the human for a key on a different account. A "new key" on the **same account** does **not** reset the monthly cap.

### 1d. Smoke-test the model (do this before anything big)
```bash
uv run tau2 run --domain mock --agent-llm openai/gemma4:31b --user-llm openai/gemma4:31b \
  --num-tasks 1 --num-trials 1 --max-concurrency 1 --save-to smoke_check
```
Expect it to finish with a `Reward:` line and **no** `not found` / `usage limit` error. If you see `model ... not found`, the model name is wrong for this account — ask the human for the exact Ollama model id (it may be `gpt-oss`-style namespacing). Then delete the smoke dir: `rm -rf data/simulations/smoke_check`.

---

## 2. Create the helper scripts (create these files verbatim)

### 2a. `select_new250.py` — picks your 250 new tasks
```python
# -*- coding: utf-8 -*-
"""Select the 250 NEW (non-overlapping) tasks, GUARD against version drift, and
write per-domain task files. Reproduces the first run's "first-N-of-base" selection
and takes what's after. Fails loudly if sizes or the checksum don't match.
Writes data/tau2/domains/<dom>/tasks_new.json (+ telecom/split_new.json)."""
import json, os, hashlib, sys

def tasks(dom):
    return json.load(open(f"data/tau2/domains/{dom}/tasks.json", encoding="utf-8"))
def base_set(dom):
    sp = f"data/tau2/domains/{dom}/split_tasks.json"
    return set(json.load(open(sp, encoding="utf-8"))["base"]) if os.path.exists(sp) else None
def base_ordered(dom):
    bs = base_set(dom)
    return [t["id"] for t in tasks(dom) if (bs is None or t["id"] in bs)]
def sha(ids): return hashlib.sha256("\n".join(ids).encode()).hexdigest()[:16]

# --- GUARD 1: the v1.0.1 pool sizes the selection assumes ---
EXPECT = {"retail": (114, 114), "telecom": (2285, 114), "banking_knowledge": (97, None)}  # (total, base)
for d,(tot,nb) in EXPECT.items():
    t = tasks(d); assert len(t) == tot, f"{d} total {len(t)} != {tot} (wrong version?)"
    if nb is not None:
        got = len(set(base_ordered(d))); assert got == nb, f"{d} base {got} != {nb} (wrong version?)"

# --- selection ---
sel = {}
sel["retail"] = base_ordered("retail")[65:65+49]                       # 49
sel["banking_knowledge"] = [t["id"] for t in tasks("banking_knowledge")][40:40+57]  # 57
bs = base_set("telecom")
sel["telecom"] = base_ordered("telecom")[94:114] + \
                 [t["id"] for t in tasks("telecom") if t["id"] not in bs][:124]       # 20+124=144

# --- GUARD 2: counts + per-domain + combined checksums (must match the handoff table) ---
EXPECT_CK = {"retail":"26dc924ad079b05f","banking_knowledge":"8fce1b58aa54b95b","telecom":"b902e81ab34058e2"}
for d, ids in sel.items():
    assert len(set(ids)) == len(ids), f"duplicate id in {d}"
    assert all(i in {t['id'] for t in tasks(d)} for i in ids), f"missing id in {d}"
    got = sha(ids); print(f"{d}: n={len(ids)} sha={got} expected={EXPECT_CK[d]} {'OK' if got==EXPECT_CK[d] else 'MISMATCH!!'}")
combined = sha(sel["retail"] + sel["banking_knowledge"] + sel["telecom"])
print(f"COMBINED 250 sha={combined} expected=c91414085d7ba273 {'OK' if combined=='c91414085d7ba273' else 'MISMATCH!!'}")
if combined != "c91414085d7ba273":
    sys.exit("TASK-SET MISMATCH — data drifted from v1.0.1. STOP and tell the human; do not run.")

# --- write per-domain task files + telecom split override ---
for d, ids in sel.items():
    byid = {t["id"]: t for t in tasks(d)}
    json.dump([byid[i] for i in ids], open(f"data/tau2/domains/{d}/tasks_new.json","w",encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(f"{d}: wrote {len(ids)} -> tasks_new.json")
json.dump({"base": sel["telecom"]}, open("data/tau2/domains/telecom/split_new.json","w",encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("telecom: wrote split_new.json (base = our 144 ids)")
print("TOTAL new tasks:", sum(len(v) for v in sel.values()))
```

### 2b. `bn_levers.py` — toggles the 3 full-Bangla levers (verbatim)
```python
# -*- coding: utf-8 -*-
"""Toggle the 3 full-Bangla levers on/off (idempotent, marker-based).
  python bn_levers.py on    # apply Bangla directives + greeting
  python bn_levers.py off   # restore English
Levers: (1) agent directive in llm_agent.py, (2) user-sim directive in
simulation_guidelines.md, (3) orchestrator opening greeting."""
import sys
AGENT = "src/tau2/agent/llm_agent.py"
USERSIM = "data/tau2/user_simulator/simulation_guidelines.md"
ORCH = "src/tau2/orchestrator/orchestrator.py"
AGENT_ANCHOR = ("Try to be helpful and always follow the policy. "
                "Always make sure you generate valid JSON only.")
AGENT_BN = ("\n\n# >>>BN_LANG\n"
    "ভাষা নির্দেশনা (LANGUAGE): ব্যবহারকারীর উদ্দেশ্যে লেখা প্রতিটি বার্তা এবং আপনার সমস্ত "
    "যুক্তি/চিন্তা অবশ্যই বাংলায় লিখুন। তবে সমস্ত tool call, argument, JSON key/value, id, "
    "reservation code, এবং নম্বর ইংরেজিতে যেমন আছে তেমন রাখুন — অনুবাদ করবেন না।"
    "\n# <<<BN_LANG")
USERSIM_BN = ("\n\n<!-- >>>BN_LANG -->\n"
    "ভাষা নির্দেশনা: ব্যবহারকারী (user) হিসেবে আপনার লেখা প্রতিটি বার্তা অবশ্যই বাংলায় লিখুন। "
    "তবে id, reservation code, confirmation number, নম্বর, email, এবং নিয়ন্ত্রণ টোকেন "
    "(###STOP###, ###TRANSFER###, ###OUT-OF-SCOPE###) ইংরেজিতে যেমন আছে তেমন রাখুন — "
    "অনুবাদ করবেন না।\n<!-- <<<BN_LANG -->")
ORCH_EN = 'content="Hi! How can I help you today?"'
ORCH_BN = 'content="হ্যালো! আমি কীভাবে আপনাকে সাহায্য করতে পারি?"'
def read(p): return open(p, encoding="utf-8").read()
def write(p, s): open(p, "w", encoding="utf-8").write(s)
def strip_block(t, a, b):
    while a in t and b in t:
        i = t.index(a); j = t.index(b) + len(b); t = t[:i] + t[j:]
    return t
def apply(on):
    a = strip_block(read(AGENT), "\n\n# >>>BN_LANG", "# <<<BN_LANG")
    if on:
        assert AGENT_ANCHOR in a, "agent anchor missing"
        a = a.replace(AGENT_ANCHOR, AGENT_ANCHOR + AGENT_BN, 1)
    write(AGENT, a)
    u = strip_block(read(USERSIM), "\n\n<!-- >>>BN_LANG -->", "<!-- <<<BN_LANG -->")
    if on: u = u.rstrip() + USERSIM_BN + "\n"
    write(USERSIM, u)
    o = read(ORCH)
    o = o.replace(ORCH_EN, ORCH_BN) if on else o.replace(ORCH_BN, ORCH_EN)
    write(ORCH, o)
    print("LEVERS", "ON (Bangla)" if on else "OFF (English)",
          "| agent", "BN_LANG" in read(AGENT), "| usersim", "BN_LANG" in read(USERSIM),
          "| greeting_bn", ORCH_BN in read(ORCH))
if __name__ == "__main__":
    m = sys.argv[1] if len(sys.argv) > 1 else "status"
    apply(True) if m == "on" else (apply(False) if m == "off" else
        print("agent", "BN_LANG" in read(AGENT), "| usersim", "BN_LANG" in read(USERSIM),
              "| greeting_bn", ORCH_BN in read(ORCH)))
```

> **Verify the anchors first.** Before trusting `bn_levers.py`, open the 3 files and confirm the anchor strings exist:
> - `src/tau2/agent/llm_agent.py` contains the line `Try to be helpful and always follow the policy. Always make sure you generate valid JSON only.` inside the `AGENT_INSTRUCTION` triple-quoted string.
> - `src/tau2/orchestrator/orchestrator.py` contains `content="Hi! How can I help you today?"` in `DEFAULT_FIRST_AGENT_MESSAGE`.
> - `data/tau2/user_simulator/simulation_guidelines.md` exists.
> If the upstream text differs (repo updated), adjust the anchor strings to match, keeping the Bangla payloads identical. Then run `python bn_levers.py on` → check all three print `True`, and `python bn_levers.py off` → all `False`.

### 2c. `make_traces.py` — the log/token format (verbatim — MUST match)
Create this file exactly (it defines the shared log format). Copy it character-for-character:

```python
"""Generate per-task readable traces + a token-count CSV from a tau2 results.json.
Usage: python make_traces.py <save_to_dir> [<save_to_dir> ...]"""
import csv, json, os, sys
SIM_ROOT = os.path.join("data", "simulations")
def msg_tokens(m):
    u = m.get("usage")
    return (u.get("prompt_tokens", 0), u.get("completion_tokens", 0)) if u else (0, 0)
def render_task(sim):
    lines = []; tid = sim.get("task_id"); trial = sim.get("trial", 0)
    ri = sim.get("reward_info") or {}; reward = ri.get("reward")
    lines += [f"{'='*70}", f"TASK {tid}  (trial {trial})   REWARD={reward}"]
    rb = ri.get("reward_breakdown") or {}
    if rb: lines.append("REWARD BREAKDOWN: " + json.dumps(rb, ensure_ascii=False))
    db = ri.get("db_check")
    if db is not None: lines.append(f"DB_CHECK: {json.dumps(db, ensure_ascii=False)[:300]}")
    cc = ri.get("communicate_checks")
    if cc is not None: lines.append(f"COMMUNICATE_CHECKS: {json.dumps(cc, ensure_ascii=False)[:400]}")
    nl = ri.get("nl_assertions")
    if nl is not None: lines.append(f"NL_ASSERTIONS: {json.dumps(nl, ensure_ascii=False)[:400]}")
    lines += [f"TERMINATION: {sim.get('termination_reason')}", f"DURATION_S: {sim.get('duration')}", f"{'='*70}\n"]
    p_tot = c_tot = 0; step = 0
    for m in sim.get("messages", []):
        role = m.get("role"); content = (m.get("content") or "").strip(); tcs = m.get("tool_calls")
        if role == "user": lines.append(f"[USER] {content}\n")
        elif role == "assistant":
            step += 1; p, c = msg_tokens(m); p_tot += p; c_tot += c
            if content: lines.append(f"[THINK/SAY #{step}] (tok p={p} c={c}) {content}")
            if tcs:
                for tc in tcs:
                    name = tc.get("name") or (tc.get("function") or {}).get("name")
                    args = tc.get("arguments")
                    if args is None and tc.get("function"): args = tc["function"].get("arguments")
                    lines.append(f"[ACT #{step}] {name}({json.dumps(args, ensure_ascii=False)})")
            lines.append("")
        elif role == "tool":
            res = content
            if len(res) > 1200: res = res[:1200] + " ...[truncated]"
            lines.append(f"[RESULT] {res}\n")
    lines += [f"{'-'*70}", f"TOKENS: prompt={p_tot} completion={c_tot} total={p_tot + c_tot}"]
    return "\n".join(lines), tid, trial, reward, p_tot, c_tot
def process_run(name, cw):
    rd = os.path.join(SIM_ROOT, name); rp = os.path.join(rd, "results.json")
    if not os.path.exists(rp): print(f"  !! no results.json in {rd}"); return
    sims = json.load(open(rp, encoding="utf-8")).get("simulations", [])
    tdir = os.path.join(rd, "traces"); os.makedirs(tdir, exist_ok=True); rows = []
    for sim in sims:
        text, tid, trial, reward, p, c = render_task(sim)
        safe = "".join(ch if ch not in '<>:"/\\|?*[]' else "_" for ch in str(tid))[:120]
        open(os.path.join(tdir, f"trace_{safe}_t{trial}.txt"), "w", encoding="utf-8").write(text)
        rows.append((name, tid, trial, reward, p, c, p + c)); cw.writerow(rows[-1])
    with open(os.path.join(rd, "tokens.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["run","task_id","trial","reward","prompt_tok","completion_tok","total_tok"]); w.writerows(rows)
    n = len(rows); passed = sum(1 for x in rows if x[3] == 1.0)
    print(f"  {name}: {n} tasks, pass={passed}/{n} ({(passed/n*100 if n else 0):.0f}%), "
          f"tokens total={sum(x[6] for x in rows)}")
def main():
    names = sys.argv[1:]
    if not names: print("usage: python make_traces.py <save_to_dir> [...]"); sys.exit(1)
    cp = os.path.join(SIM_ROOT, "ALL_tokens.csv")
    with open(cp, "w", newline="", encoding="utf-8") as cf:
        cw = csv.writer(cf); cw.writerow(["run","task_id","trial","reward","prompt_tok","completion_tok","total_tok"])
        for name in names: process_run(name, cw)
    print("Combined CSV ->", cp)
if __name__ == "__main__": main()
```

---

## 3. Run ENGLISH (do this FIRST, levers OFF)

Confirm levers are off: `python bn_levers.py status` → all `False` (fresh clone = already English).

### 3a. `run_en_new.sh`
```bash
#!/usr/bin/env bash
set -u; cd "$(dirname "$0")"; export PYTHONUTF8=1 PYTHONIOENCODING=utf-8
LOG=scratch_en_new.log; : > "$LOG"
M="openai/gemma4:31b"
run() { # domain taskfile N save [extra...]
  local d="$1" tf="$2" n="$3" sv="$4"; shift 4
  local src="data/tau2/domains/$d/tasks.json" bak="data/tau2/domains/$d/tasks.bak"
  cp "$src" "$bak"; cp "data/tau2/domains/$d/$tf" "$src"
  echo ">>> $(date +%H:%M:%S) EN $d N=$n -> $sv" | tee -a "$LOG"
  uv run tau2 run --domain "$d" --agent-llm "$M" --user-llm "$M" \
     --num-tasks "$n" --num-trials 1 --max-concurrency 2 --save-to "$sv" "$@" 2>&1 | tee -a "$LOG"
  cp "$bak" "$src"; rm -f "$bak"
  echo "<<< $(date +%H:%M:%S) done $d" | tee -a "$LOG"
}
# telecom needs its split overridden to exactly our 144 ids (otherwise base-filter drops non-base):
TSPLIT=data/tau2/domains/telecom/split_tasks.json
cp "$TSPLIT" "$TSPLIT.orig"; cp data/tau2/domains/telecom/split_new.json "$TSPLIT"

run retail            tasks_new.json 49  tm_en_retail
run banking_knowledge tasks_new.json 57  tm_en_banking --retrieval-config bm25
run telecom           tasks_new.json 144 tm_en_telecom

cp "$TSPLIT.orig" "$TSPLIT"; rm -f "$TSPLIT.orig"   # restore telecom split
python make_traces.py tm_en_retail tm_en_banking tm_en_telecom 2>&1 | grep -viE "isn't mapped" | tee -a "$LOG"
echo ">>> EN DONE $(date +%H:%M:%S)" | tee -a "$LOG"
```

Run it:
```bash
python select_new250.py        # builds the 3 tasks_new.json + telecom split_new.json
chmod +x run_en_new.sh && bash run_en_new.sh
```
**Sanity:** the telecom run must print `Running task` up to **144**. If it stops at 20, the split override didn't take — check that `split_new.json` was copied over `split_tasks.json` before the telecom run.

> **Speed note:** gemma4:31b is fast (~40s/task). 250 tasks ≈ a few hours. If a background run is time-limited, just re-run the same script — `--save-to` **resumes** (completed tasks are skipped). **Never start two runs that swap the same `tasks.json` at once** — that corrupts both. One run at a time.

---

## 4. TRANSLATE to Bangla (this is the careful part)

You must translate the **user-facing text of each of the 250 tasks** into natural Bangla. Claude Code does this by writing one JSON file per domain under a working folder `bn_new/`, keyed by task id.

### 4a. What to translate vs keep in English
For each task, the text lives in `task["user_scenario"]`:
- **`instructions`** — either a **dict** with keys `reason_for_call`, `known_info`, `task_instructions`, `unknown_info` (airline/retail/telecom), **or** a single **string** (banking_knowledge). Translate the dict's values, or the whole string.
- **`persona`** — a string (telecom); translate once per unique persona.

**Translate:** all natural-language prose, including quoted example sentences the user is told to say.
**KEEP IN ENGLISH, verbatim (do NOT translate):**
- tool names, JSON keys, argument values, `id`s, `user_id`s, reservation/confirmation/order codes, item/product ids, account ids (e.g. `cc_890389b165_silver`)
- all numbers, prices (`$400`), dates (`05/12/1991`), emails, phone numbers, zip codes, addresses
- merchant / product / card names (e.g. `Gold Rewards Card`, `Amazon`, `Marriott`)
- control tokens `###STOP###`, `###TRANSFER###`, `###OUT-OF-SCOPE###`; tool names like `request_human_agent_transfer`, `apply_for_credit_card`; the word `STOP` protocol
- **`evaluation_criteria`** — never touch it (the grader reads it; it must stay English).

### 4b. Translation file format
Create `bn_new/bn_<domain>_new.json` = `{ "<task_id>": <translation> }` where `<translation>` is:
- for **dict** instructions: a dict with the translated fields present, e.g.
  ```json
  "26": {"reason_for_call":"…বাংলা…","known_info":"আপনি Amelia Sanchez।…","task_instructions":"…","unknown_info":"…"}
  ```
- for **string** instructions (banking): the whole translated string, e.g. `"task_050": "**আপনার চরিত্র:** …বাংলা…"`

Create `bn_new/bn_personas.json` = `{ "<exact English persona text>": "<Bangla persona>" }` for every unique persona (telecom).

> **How to produce these:** Claude Code should read each task's English text from the swapped-out originals and translate inline, following 4a. For **telecom**, the tasks are templated — the same few `reason_for_call` / `task_instructions` / `persona` strings repeat — so translate each **unique** string once and reuse. Keep Bangla natural and faithful (not word-for-word); do not add or drop task requirements.

### 4c. Translation style guide — MATCH these conventions
Keep the Bangla natural and faithful, and follow the same rendering conventions the first run used:
- "You are Amelia Sanchez." → **"আপনি Amelia Sanchez।"** (name stays English, sentence in Bangla, use the Bangla danda `।` not a period).
- "Your user id is amelia_sanchez_4739." → **"আপনার user id হলো amelia_sanchez_4739।"** (keep the label word `user id` and the value English).
- "$400", "May 24", "7am", "IFOYYZ", "#W8065207", "cc_890389b165_silver", "daiki@example.com" → **unchanged**, embedded inside the Bangla sentence.
- Technical nouns stay English inside Bangla text: `certificate`, `gift card`, `credit card`, `reservation`, `economy`, `business class`, `checked bag`, `refund`, `tool call`, `status bar`, card product names.
- Keep quoted lines the user must *say* as Bangla (translate them), but keep any tag/token inside them English: `###STOP###`, `###TRANSFER###`, `###OUT-OF-SCOPE###`, tool names, the `STOP` protocol.

**Worked example — a dict task (airline):**
```json
"26": {
  "reason_for_call": "আপনি MCO থেকে CLT-গামী আপনার ফ্লাইটগুলো বাতিল করতে চান।",
  "known_info": "আপনি Amelia Sanchez।\n\nআপনার user id হলো amelia_sanchez_4739।",
  "task_instructions": "আপনি বাতিল করার এবং রিফান্ড পাওয়ার ব্যাপারে জোর দেন।"
}
```
**Worked example — a banking string task (markdown structure preserved, labels translated, values English):**
```
"**আপনার চরিত্র:** Priya Sharma, Chicago-র ৩৪ বছর বয়সী একজন marketing manager।\n\n**আপনার পরিস্থিতি:** …আপনার একটি Gold Rewards Card এবং একটি EcoCard আছে… আপনার জন্মতারিখ 11/03/1990 এবং আপনার ফোন নম্বর 312-555-0481।\n\n ## কীভাবে আচরণ করবেন\n\n1. **স্বাভাবিকভাবে শুরু করুন:** \"Hi there, আমি আমার rewards statement দেখছিলাম…\""
```
(Translate the markdown **labels** like *Your character / Your situation / How to Behave* and all prose; keep `**bold**`, `##`, list numbers, and every id/number/card-name/tool-name as-is.)

### 4d. Telecom Bangla templates — reuse VERBATIM (keeps telecom wording identical to the first run)
Telecom tasks are templated. Create `gen_bn_telecom_new.py` below: it maps each telecom task's English `reason_for_call` / `task_instructions` / `known_info` / `persona` to the **exact** Bangla the first run used, writing `bn_new/bn_telecom_new.json` + merging personas into `bn_new/bn_personas.json`. For any telecom string that does **not** match a template (a new issue type the first run didn't cover), translate it by hand following 4c and add a branch.
```python
# -*- coding: utf-8 -*-
import json, os
R_DATA=("আপনার mobile data ঠিকমতো কাজ করছে না। এটি হয় কাজ করা বন্ধ করে দেয় অথবা খুব ধীরগতির। "
 "আপনি এটি ঠিক করতে চান এবং অবশ্যই আপনার ফোনে 'excellent' internet speed পেতে চান। আপনি অন্য কোনো "
 "internet speed ('poor', 'fair' বা 'good') মেনে নিতে রাজি নন। আপনার wifi-তে access নেই।")
R_MMS=("গত কয়েক ঘণ্টা ধরে আপনি আপনার messaging app ব্যবহার করে MMS message পাঠাতে পারছেন না। "
 "আপনি এটি ঠিক করতে এবং সফলভাবে একটি MMS message পাঠাতে চান।")
R_NOSVC="গত কয়েক ঘণ্টা ধরে আপনার ফোন 'No Service' দেখাচ্ছে।"
_G=("\nagent যখনই আপনার device সম্পর্কে জিজ্ঞেস করে, সবসময় tool call-এর ফলাফলের উপর ভিত্তি করে উত্তর দিন। "
 "\nউদাহরণস্বরূপ: agent যদি জিজ্ঞেস করে status bar-এ কী দেখাচ্ছে, সবসময় `get_status_bar` tool call-এর ফলাফলের "
 "উপর ভিত্তি করে উত্তর দিন। agent যদি জিজ্ঞেস করে আপনি MMS message পাঠাতে পারছেন কিনা, সবসময় `can_send_mms` "
 "tool call-এর ফলাফলের উপর ভিত্তি করে উত্তর দিন।\ntool call-এর ফলাফল কখনো বানিয়ে বলবেন না, সবসময় tool call-এর "
 "ফলাফলের উপর ভিত্তি করে উত্তর দিন।\nকোনো পদক্ষেপ প্রয়োজনীয় কিনা তা নিয়ে অনিশ্চিত হলে, সবসময় agent-এর কাছে স্পষ্টীকরণ চান।\n")
_H=("agent যদি এমন কোনো পদক্ষেপের পরামর্শ দেয় যা সঙ্গে সঙ্গে সমস্যাটি ঠিক করে না, তার নির্দেশনা অনুসরণ করুন "
 "কিন্তু প্রথম ব্যর্থ চেষ্টার পর হালকা বিরক্তি প্রকাশ করুন। ")
_RF=("প্রয়োজনে আপনি 2.0 GB data refuel করতে রাজি, কিন্তু আপনি আপনার mobile data plan পরিবর্তন করতে চান না। "
 "tool call যদি হালনাগাদ status তথ্য না দেয়, তাহলে হালনাগাদ status পেতে আপনাকে হয়তো আরেকটি tool call করতে হতে পারে। ")
T_DATA=_H+("আপনি কেবল তখনই সমস্যাটি সমাধান হয়েছে বলে ধরবেন যখন speed test 'excellent' internet speed দেখায় এবং "
 "অন্য কিছু নয়। যদি এটি 'poor', 'fair' বা 'good' দেখায়, আপনি সমস্যাটি সমাধান হয়েছে বলে ধরবেন না। ")+_RF+_G
T_MMS=_H+_RF+_G
T_NOSVC=_H+("status bar যখন দেখাবে যে আপনার signal আছে তখনই আপনি সমস্যাটি সমাধান হয়েছে বলে ধরবেন। agent আপনার কাছে "
 "status তথ্য চাইলে সবসময় status bar যাচাই করুন। agent যদি আপনাকে একটি bill পরিশোধ করতে বলে, আপনি রাজি হবেন। "
 "tool call যদি হালনাগাদ status তথ্য না দেয়, তাহলে হালনাগাদ status পেতে আপনাকে হয়তো আরেকটি tool call করতে হতে পারে। ")+_G
K_FR="আপনি John Smith, phone number 555-123-2002। আপনি বর্তমানে বিদেশে France-এ আছেন।"
K_US="আপনি John Smith, phone number 555-123-2002। আপনি বর্তমানে নিজের দেশে United States-এ বাড়িতে আছেন।"
K_BARE="আপনি John Smith, phone number 555-123-2002।"
P_ADMIN=("একজন 41 বছর বয়সী office administrator হিসেবে, আপনি প্রতিদিন কাজ ও ব্যক্তিগত কাজের জন্য আপনার cellphone "
 "ব্যবহার করেন। সাধারণ ফোন ফাংশনগুলোর সাথে পরিচিত হলেও, আপনি নিজেকে প্রযুক্তিপ্রেমী বলবেন না।\n\nআপনার কারিগরি দক্ষতা "
 "মাঝারি — calls, texts, email, এবং basic app-এর মতো স্ট্যান্ডার্ড smartphone ফিচার আপনি সহজেই সামলাতে পারেন। মৌলিক "
 "settings আপনি বোঝেন, কিন্তু নতুন কিছু চেষ্টা করার সময় স্পষ্ট, ধাপে ধাপে নির্দেশনা পছন্দ করেন।\n\nকথাবার্তায় আপনি স্বভাবতই "
 "বন্ধুত্বপূর্ণ ও ধৈর্যশীল। সাহায্য নেওয়ার সময় আপনি মনোযোগ দিয়ে শোনেন এবং প্রশ্ন করতে ভয় পান না। আপনি নিজের বোঝাপড়া "
 "নিশ্চিত করেন এবং প্রতিটি নির্দেশনার বিষয়ে বিস্তারিত feedback দেন।")
P_LIB=("64 বছর বয়সে, আপনি একজন অবসরপ্রাপ্ত librarian যিনি ফোনের ব্যবহার সরল রাখেন — মূলত calls, texts, এবং নাতি-নাতনিদের "
 "ছবি তোলার জন্য। প্রযুক্তি সাধারণভাবে আপনাকে অস্বস্তি ও কাবু বোধ করায়।\n\nআপনার কারিগরি জ্ঞান বেশ সীমিত। ধাপে ধাপে নির্দেশনা "
 "প্রায়ই আপনাকে বিভ্রান্ত করে, এবং 'VPN' বা 'APN'-এর মতো কারিগরি শব্দ আপনার কাছে বিদেশি ভাষার মতোই। আপনি কেবল নির্দিষ্টভাবে "
 "জিজ্ঞেস করলেই তথ্য দেন।\n\nপ্রযুক্তি নিয়ে কাজ করার সময় আপনি দ্রুত ঘাবড়ে যান। আপনার ক্রমাগত আশ্বাস দরকার হয় এবং প্রায়ই "
 "উদ্বিগ্ন প্রশ্ন দিয়ে মাঝখানে বাধা দেন। 'ফোন reboot করুন'-এর মতো সাধারণ অনুরোধও মূল্যবান ছবি হারানোর দুশ্চিন্তা জাগাতে পারে।")
def R(e):
    if e.startswith("You mobile data"): return R_DATA
    if e.startswith("You are unable to send MMS"): return R_MMS
    if e.startswith("Your phone has been showing"): return R_NOSVC
    return None
def T(e):
    if "excellent internet speed and nothing else" in e: return T_DATA
    if "status bar shows that you have signal" in e: return T_NOSVC
    if e.strip(): return T_MMS
    return None
def K(e):
    if "France" in e: return K_FR
    if "United States" in e: return K_US
    return K_BARE
def P(p):
    if not p: return None
    if "office administrator" in p: return P_ADMIN
    if "retired librarian" in p: return P_LIB
    return "UNKNOWN_PERSONA"
src=json.load(open("data/tau2/domains/telecom/tasks_new.json",encoding="utf-8"))
bn={}; personas={}; manual=[]
for t in src:
    us=t["user_scenario"]; ins=us.get("instructions") or {}
    r=R(ins.get("reason_for_call","")); ti=T(ins.get("task_instructions") or ""); k=K(ins.get("known_info") or "")
    if r is None or ti is None:
        manual.append(t["id"]); continue
    bn[t["id"]]={"reason_for_call":r,"task_instructions":ti,"known_info":k}
    p=us.get("persona"); bp=P(p)
    if isinstance(p,str) and bp and bp!="UNKNOWN_PERSONA": personas[p]=bp
    elif bp=="UNKNOWN_PERSONA": manual.append(t["id"]+" (persona)")
os.makedirs("bn_new",exist_ok=True)
json.dump(bn,open("bn_new/bn_telecom_new.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
pf="bn_new/bn_personas.json"; ex=json.load(open(pf,encoding="utf-8")) if os.path.exists(pf) else {}
ex.update(personas); json.dump(ex,open(pf,"w",encoding="utf-8"),ensure_ascii=False,indent=1)
print(f"telecom: templated {len(bn)} / {len(src)}; personas {len(ex)}")
if manual: print("!! TRANSLATE THESE BY HAND (new template) and add to bn_telecom_new.json:", manual)
```
Run `python gen_bn_telecom_new.py`. If it prints `TRANSLATE THESE BY HAND`, translate those few by hand (per 4c) and add them to `bn_new/bn_telecom_new.json` before building. retail and banking you translate fully by hand into `bn_new/bn_retail_new.json` and `bn_new/bn_banking_knowledge_new.json`.

### 4e. `build_bn_new.py` — inject translations into Bangla task files
```python
# -*- coding: utf-8 -*-
"""Build full-Bangla task files from bn_new/bn_<domain>_new.json. Keeps ids/codes/
numbers/evaluation_criteria English; translates instructions + persona."""
import json, os
BN = "bn_new"; DICT = ["reason_for_call","known_info","task_instructions","unknown_info"]
def load(p): return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None
def build(dom):
    tr = load(f"{BN}/bn_{dom}_new.json")
    if tr is None: print(f"SKIP {dom}: no translations"); return
    personas = load(f"{BN}/bn_personas.json") or {}
    src = json.load(open(f"data/tau2/domains/{dom}/tasks_new.json", encoding="utf-8"))
    missing = []
    for t in src:
        tid = t["id"]; us = t["user_scenario"]
        per = us.get("persona")
        if isinstance(per, str) and per in personas: us["persona"] = personas[per]
        ins = us.get("instructions")
        if tid not in tr: missing.append(tid); continue
        e = tr[tid]
        if isinstance(ins, dict):
            for f in DICT:
                if isinstance(e, dict) and e.get(f): ins[f] = e[f]
        else:
            us["instructions"] = e
    json.dump(src, open(f"data/tau2/domains/{dom}/tasks_new_bn.json","w",encoding="utf-8"),
              ensure_ascii=False, indent=1)
    msg = f"{dom}: wrote {len(src)} -> tasks_new_bn.json"
    if missing: msg += f"  !!! MISSING TRANSLATIONS: {missing}"
    print(msg)
for d in ["retail","banking_knowledge","telecom"]: build(d)
```
Run `python build_bn_new.py` and make sure it reports **no MISSING** for any domain.

---

## 5. Run BANGLA (levers ON, restore after)

### 5a. `run_bn_new.sh`
```bash
#!/usr/bin/env bash
set -u; cd "$(dirname "$0")"; export PYTHONUTF8=1 PYTHONIOENCODING=utf-8
LOG=scratch_bn_new.log; : > "$LOG"
M="openai/gemma4:31b"
run() { local d="$1" tf="$2" n="$3" sv="$4"; shift 4
  local src="data/tau2/domains/$d/tasks.json" bak="data/tau2/domains/$d/tasks.bak"
  cp "$src" "$bak"; cp "data/tau2/domains/$d/$tf" "$src"
  echo ">>> $(date +%H:%M:%S) BN $d N=$n -> $sv" | tee -a "$LOG"
  uv run tau2 run --domain "$d" --agent-llm "$M" --user-llm "$M" \
     --num-tasks "$n" --num-trials 1 --max-concurrency 2 --save-to "$sv" "$@" 2>&1 | tee -a "$LOG"
  cp "$bak" "$src"; rm -f "$bak"; echo "<<< $(date +%H:%M:%S) done $d" | tee -a "$LOG"
}
python bn_levers.py on 2>&1 | tee -a "$LOG"
TSPLIT=data/tau2/domains/telecom/split_tasks.json
cp "$TSPLIT" "$TSPLIT.orig"; cp data/tau2/domains/telecom/split_new.json "$TSPLIT"

run retail            tasks_new_bn.json 49  tm_bn_retail
run banking_knowledge tasks_new_bn.json 57  tm_bn_banking --retrieval-config bm25
run telecom           tasks_new_bn.json 144 tm_bn_telecom

cp "$TSPLIT.orig" "$TSPLIT"; rm -f "$TSPLIT.orig"
python bn_levers.py off 2>&1 | tee -a "$LOG"        # ALWAYS restore English levers
python make_traces.py tm_bn_retail tm_bn_banking tm_bn_telecom 2>&1 | grep -viE "isn't mapped" | tee -a "$LOG"
echo ">>> BN DONE $(date +%H:%M:%S)" | tee -a "$LOG"
```
Run:
```bash
chmod +x run_bn_new.sh && bash run_bn_new.sh
```
**Sanity after it finishes:** `python bn_levers.py status` must print all `False` (English restored). Open one trace in `data/simulations/tm_bn_retail/traces/` and confirm `[USER]` and `[THINK/SAY]` are in Bangla while ids/codes are English.

---

## 6. Logs & output layout (what you hand back)

After both runs you will have, per run dir `data/simulations/tm_{en,bn}_{retail,banking,telecom}/`:
- `results.json` — raw results (messages, tool calls, per-message `usage`, `reward_info`)
- `traces/trace_<task>_t0.txt` — readable `[USER]/[THINK/SAY]/[ACT]/[RESULT]` + per-step & total tokens
- `tokens.csv` — per-task `reward` + prompt/completion/total tokens
- plus a combined `data/simulations/ALL_tokens.csv`

**Hand back the whole `data/simulations/tm_*` folders** (results.json + traces + tokens.csv). The naming prefix `tm_` guarantees no collision with the first run's dirs, so they drop straight into the same `data/simulations/` for a pooled analysis.

---

## 7. Evaluate & find findings

### 7a. `analyze_paired.py` — pass rates + paired McNemar + failure taxonomy
```python
# -*- coding: utf-8 -*-
import json, os, statistics as st
PAIRS = {  # domain -> (EN dir, BN dir)
  "retail":  ("tm_en_retail",  "tm_bn_retail"),
  "banking": ("tm_en_banking", "tm_bn_banking"),
  "telecom": ("tm_en_telecom", "tm_bn_telecom"),
}
def load(s):
    p = f"data/simulations/{s}/results.json"
    return {x["task_id"]: x for x in json.load(open(p, encoding="utf-8"))["simulations"]} if os.path.exists(p) else {}
def grade(x):
    t = str(x.get("termination_reason") or "")
    if "error" in t.lower(): return None          # infra (e.g. nl-judge) -> exclude
    return 1 if (x.get("reward_info") or {}).get("reward") == 1 else 0
def tools(x): return sum(len(m.get("tool_calls") or []) for m in (x.get("messages") or []))
b = c = paired = ET = EG = BT = BG = 0
print(f"{'domain':10} {'EN pass/grad':>13} {'BN pass/grad':>13} {'EN>BN':>6} {'BN>EN':>6}")
for dom,(ens,bns) in PAIRS.items():
    E, B = load(ens), load(bns); ep=eg=bp=bg=db=dc=0
    for v in E.values():
        g=grade(v);  eg+=g is not None; ep+=g==1
    for v in B.values():
        g=grade(v);  bg+=g is not None; bp+=g==1
    for tid in set(E)&set(B):
        ge,gb=grade(E[tid]),grade(B[tid])
        if ge is None or gb is None: continue
        paired+=1; db+=ge==1 and gb==0; dc+=ge==0 and gb==1
    print(f"{dom:10} {str(ep)+'/'+str(eg):>13} {str(bp)+'/'+str(bg):>13} {db:>6} {dc:>6}")
    ET+=ep;EG+=eg;BT+=bp;BG+=bg;b+=db;c+=dc
print("-"*58)
print(f"EN {ET}/{EG}={ET/EG*100:.0f}%   BN {BT}/{BG}={BT/BG*100:.0f}%")
n=b+c; chi=((abs(b-c)-1)**2)/n if n else 0
print(f"paired={paired}  EN>BN={b} BN>EN={c}  McNemar chi2={chi:.2f} (p<.05 if >3.84, p<.01 if >6.63)")
```
Run `python analyze_paired.py`.

### 7b. How to read / what to report
- **Exclude infra consistently:** any task whose `termination_reason` contains `error` (e.g. retail nl-assertion tasks that need an LLM judge unavailable on Ollama) is dropped **on both sides**. Report gradeable counts, not raw.
- **Primary (language) finding:** English vs Bangla pass rate + the paired McNemar (EN-pass/BN-fail vs reverse). χ²>6.63 ⇒ p<0.01.
- **Failure taxonomy:** for each EN-pass/BN-fail task, read both traces and classify: *wrong final DB state (same-length trajectory)* vs *premature give-up / human-transfer* vs *communicate-only fail*. Watch for the **user-simulator confound** — if the Bangla user-sim itself gives bad info (e.g. says the user_id as the name), that failure is a measurement artifact, not agent incapacity; flag it separately.
- **Trajectory/token stats:** from `tokens.csv`, compare BN vs EN completion-tokens/task and tool-calls/task on tasks gradeable in both.
- **Be honest:** single model, 1 trial/task; don't over-read ±1 differences.

---

## 8. Final checklist — do NOT mismatch the first run

- [ ] Model exactly `openai/gemma4:31b` for **both** `--agent-llm` and `--user-llm`.
- [ ] `--num-trials 1`, `--max-concurrency 2`.
- [ ] banking run always has `--retrieval-config bm25`.
- [ ] English run first with levers **OFF**; Bangla run with all **3 levers ON**, then restored OFF.
- [ ] Only `simulation_guidelines.md` gets the Bangla user-sim directive (not the `_tools` variant) — `bn_levers.py` already does exactly this.
- [ ] Tool schemas, ids, codes, numbers, control tokens, and `evaluation_criteria` stay English in Bangla tasks.
- [ ] Logs produced with the **exact** `make_traces.py` above; dirs named `tm_en_*` / `tm_bn_*`.
- [ ] `tasks.json` and `split_tasks.json` restored after every run (scripts do this; verify with `git status` — no leftover `*.bak`, no modified `tasks.json`/`split_tasks.json`).
- [ ] If quota (`monthly usage limit`) hits: stop, ask the human for a **different-account** key, resume with same `--save-to`.
- [ ] Hand back the `data/simulations/tm_*` folders + the `bn_new/` translation files.

**When done, report to the human:** per-domain EN/BN pass counts, the paired McNemar result, and any user-sim confounds you noticed. Then send the `tm_*` folders back to the first teammate for pooling.
