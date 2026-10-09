import json
from tau2.registry import registry
# telecom base-split ordered ids
ids=[t.id for t in registry.get_tasks_loader('telecom')(task_split_name='base')]
ran=set()
for d in ['en100_telecom','en_inc_telecom']:
    ran|=set(s['task_id'] for s in json.load(open(f'data/simulations/{d}/results.json',encoding='utf-8'))['simulations'])
nxt=[i for i in ids if i not in ran][:24]
assert len(nxt)==24 and not (set(nxt)&ran), 'overlap or short'
full={t['id']:t for t in json.load(open('data/tau2/domains/telecom/tasks.json',encoding='utf-8'))}
json.dump([full[i] for i in nxt],open('data/tau2/domains/telecom/tasks_add.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('wrote 24 fresh telecom tasks (0 overlap with 70 already run)')
