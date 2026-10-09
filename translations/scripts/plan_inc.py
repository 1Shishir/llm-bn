import json
from tau2.registry import registry
def ordered_ids(ts):
    return [t.id for t in registry.get_tasks_loader(ts)(task_split_name=None)]
run={'airline':'en100_airline','retail':'en100_retail','telecom':'en100_telecom','banking_knowledge':'en100_banking','mock':'en100_mock'}
for dom,endir in run.items():
    ids=ordered_ids(dom)
    ran=set(s['task_id'] for s in json.load(open(f'data/simulations/{endir}/results.json',encoding='utf-8'))['simulations'])
    rem=[i for i in ids if i not in ran]
    print(f'{dom}: split_total={len(ids)}, ran={len(ran)}, remaining={len(rem)}')
