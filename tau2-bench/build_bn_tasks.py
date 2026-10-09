"""
Build full-Bangla per-domain task files from ../bn_work/bn_<domain>.json translations.

Keeps IDs, codes, dates, amounts, and ALL evaluation_criteria in English so the
state-based grader stays valid. Only user-facing text is translated:
  - dict instructions: reason_for_call / known_info / task_instructions / unknown_info
  - str  instructions: whole string
  - persona: via ../bn_work/bn_personas.json (keyed by exact English persona text)

Writes data/tau2/domains/<domain>/tasks_bn.json (SEPARATE from English tasks.json).
Only translates the first N tasks that were actually run (the rest are dropped).
"""
import json
import os

# domain -> en100 results dir (to select the EXACT task ids the English run used)
SPECS = [("airline", "en100_airline"), ("retail", "en100_retail"),
         ("telecom", "en100_telecom"), ("banking_knowledge", "en100_banking"),
         ("mock", "en100_mock")]
DICT_FIELDS = ["reason_for_call", "known_info", "task_instructions", "unknown_info"]
BN_DIR = "../bn_work"


def load_json(p):
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None


def main():
    personas = load_json(os.path.join(BN_DIR, "bn_personas.json")) or {}
    summary = []
    for dom, endir in SPECS:
        bn = load_json(os.path.join(BN_DIR, f"bn_{dom}.json"))
        if bn is None:
            print(f"SKIP {dom}: no bn_{dom}.json yet")
            continue
        src = f"data/tau2/domains/{dom}/tasks.json"
        full = {t["id"]: t for t in json.load(open(src, encoding="utf-8"))}
        # select EXACTLY the task ids the English run executed, in that order
        en_ids = [s["task_id"] for s in json.load(
            open(f"data/simulations/{endir}/results.json", encoding="utf-8"))["simulations"]]
        tasks = [full[i] for i in en_ids if i in full]
        missing = []
        for t in tasks:
            tid = t["id"]
            us = t["user_scenario"]
            # persona
            per = us.get("persona")
            if isinstance(per, str) and per in personas:
                us["persona"] = personas[per]
            ins = us.get("instructions")
            if tid not in bn:
                missing.append(tid)
                continue
            tr = bn[tid]
            if isinstance(ins, dict):
                for f in DICT_FIELDS:
                    if f in tr and tr[f]:
                        ins[f] = tr[f]
            else:
                us["instructions"] = tr  # whole string
        out = f"data/tau2/domains/{dom}/tasks_bn.json"
        json.dump(tasks, open(out, "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        msg = f"{dom}: wrote {len(tasks)} -> tasks_bn.json"
        if missing:
            msg += f"  !!! MISSING TRANSLATIONS: {missing}"
        print(msg)
        summary.append((dom, len(tasks), len(missing)))
    print("\nSUMMARY:", summary)


if __name__ == "__main__":
    main()
