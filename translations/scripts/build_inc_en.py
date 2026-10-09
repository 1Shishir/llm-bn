import json
from tau2.registry import registry
# domain -> (how many MORE, base split name for ordering, en100 dir)
PLAN=[('airline',25,'en100_airline'),('retail',40,'en100_retail'),
      ('telecom',45,'en100_telecom'),('banking_knowledge',40,'en100_banking')]
for dom,k,endir in PLAN:
    # base-split ordered ids (same selection the runner uses)
    ids=[t.id for t in registry.get_tasks_loader(dom)(task_split_name='base')] \
        if dom=='telecom' else [t.id for t in registry.get_tasks_loader(dom)(task_split_name=None)]
    ran=set(s['task_id'] for s in json.load(open(f'data/simulations/{endir}/results.json',encoding='utf-8'))['simulations'])
    nxt=[i for i in ids if i not in ran][:k]
    assert len(nxt)==k, f'{dom}: only {len(nxt)} available, need {k}'
    assert not (set(nxt)&ran), f'{dom}: overlap!'
    full={t['id']:t for t in json.load(open(f'data/tau2/domains/{dom}/tasks.json',encoding='utf-8'))}
    out=[full[i] for i in nxt]
    json.dump(out,open(f'data/tau2/domains/{dom}/tasks_inc.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
    print(f'{dom}: wrote {len(out)} incremental tasks (0 overlap with first 100)')
