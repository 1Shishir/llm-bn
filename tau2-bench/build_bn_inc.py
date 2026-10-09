"""Build full-Bangla incremental task files, paired to the EXACT EN-run inc/add ids.
Mirrors build_bn_tasks.py: keeps ids/codes/amounts/evaluation_criteria in English;
translates reason_for_call/known_info/task_instructions/unknown_info (dict) or the
whole string (str); personas via bn_personas.json.
Outputs data/tau2/domains/<dom>/tasks_inc_bn.json (+ telecom/tasks_add_bn.json)."""
import json, os

BN = "../bn_work"
DICT_FIELDS = ["reason_for_call", "known_info", "task_instructions", "unknown_info"]


def load(p):
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None


def build(dom, endir, bnfiles, out):
    tr = {}
    for f in bnfiles:
        d = load(os.path.join(BN, f))
        if d:
            tr.update(d)
    personas = load(os.path.join(BN, "bn_personas.json")) or {}
    full = {t["id"]: t for t in json.load(
        open(f"data/tau2/domains/{dom}/tasks.json", encoding="utf-8"))}
    ids = [s["task_id"] for s in json.load(
        open(f"data/simulations/{endir}/results.json", encoding="utf-8"))["simulations"]]
    tasks = [full[i] for i in ids if i in full]
    missing = []
    for t in tasks:
        tid = t["id"]
        us = t["user_scenario"]
        per = us.get("persona")
        if isinstance(per, str) and per in personas:
            us["persona"] = personas[per]
        ins = us.get("instructions")
        if tid not in tr:
            missing.append(tid); continue
        entry = tr[tid]
        if isinstance(ins, dict):
            for fld in DICT_FIELDS:
                if isinstance(entry, dict) and fld in entry and entry[fld]:
                    ins[fld] = entry[fld]
        else:
            us["instructions"] = entry  # whole string (banking)
    json.dump(tasks, open(f"data/tau2/domains/{dom}/{out}", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    msg = f"{dom}/{out}: wrote {len(tasks)}"
    if missing:
        msg += f"  !!! MISSING: {missing}"
    print(msg)


build("airline", "en_inc_airline", ["bn_airline_inc.json"], "tasks_inc_bn.json")
build("retail", "en_inc_retail", ["bn_retail_inc.json"], "tasks_inc_bn.json")
build("banking_knowledge", "en_inc_banking",
      ["bn_banking_knowledge.json", "bn_banking_inc.json"], "tasks_inc_bn.json")
build("telecom", "en_inc_telecom", ["bn_telecom_inc.json"], "tasks_inc_bn.json")
build("telecom", "en_add_telecom", ["bn_telecom_add.json"], "tasks_add_bn.json")
