import json, os
# inc dir -> domain
M={'en_inc_airline':'airline','en_inc_retail':'retail','en_inc_telecom':'telecom','en_inc_banking':'banking_knowledge'}
plan=[]
for d,dom in M.items():
    f=f'data/simulations/{d}/results.json'
    if not os.path.exists(f):
        print(f'{d}: NO RESULTS YET'); continue
    sims=json.load(open(f,encoding='utf-8'))['simulations']
    err=[s['task_id'] for s in sims if s.get('termination_reason')=='infrastructure_error']
    if not err:
        print(f'{dom}: 0 errored'); continue
    full={t['id']:t for t in json.load(open(f'data/tau2/domains/{dom}/tasks.json',encoding='utf-8'))}
    out=[full[i] for i in err if i in full]
    json.dump(out,open(f'data/tau2/domains/{dom}/tasks_fix.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
    plan.append((dom,len(out)))
    print(f'{dom}: {len(err)} errored -> tasks_fix.json')
print('PLAN:',plan)
