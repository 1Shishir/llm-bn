import pandas as pd, json
from scipy import stats
R='./benchmarks/WorkBench-bangla-main/results/failure_pipeline/'
for k in ['ollama-gemma4-31b','ollama-gpt-oss-20b']:
    t=pd.read_csv(R+f'pilot_{k}_c6_vs_c0/task_table.csv')
    rows=[]
    for _,r in t.iterrows():
        for s,col in [('en','en_final_state'),('bn','bn_final_state')]:
            j=json.loads(r[col]) if isinstance(r[col],str) and r[col].startswith('{') else {'state_changing':[],'read_only':[],'unrecognised':[]}
            ro=j['read_only']; sc=j['state_changing']
            rows.append(dict(task=r.task_uid,side=s,domain=r.domain,pc=r.pair_class,n_ro=len(ro),n_sc=len(sc),dup_ro=len(ro)-len(set(ro)),unrec=len(j['unrecognised']),
                             first_call_is_write=int(len(ro)==0 and len(sc)>0)))
    d=pd.DataFrame(rows); w=d.pivot(index='task',columns='side',values=['n_ro','n_sc','dup_ro','unrec']).dropna()
    print('==',k,'n tasks',len(w))
    for c in ['n_ro','n_sc','dup_ro','unrec']:
        e,b=w[(c,'en')],w[(c,'bn')]
        try: p=stats.wilcoxon(e,b).pvalue
        except Exception: p=float('nan')
        print(f'{c}: EN total {int(e.sum())} BN total {int(b.sum())} (BN/EN {b.sum()/max(e.sum(),1):.2f}) Wilcoxon p={p:.3f}')
    # by pair class for read-only
    d2=d.merge(d,on=['task'],suffixes=('','_x')); 
    g=d.groupby(['pc','side'])[['n_ro','n_sc','dup_ro']].mean().round(2).unstack()
    print(g.to_string())
    # tasks where BN did no read-only before writing but EN did (skipped lookup)
    pv=d.pivot(index='task',columns='side',values='n_ro')
    skip=pv[(pv.en>0)&(pv.bn==0)]; skip2=pv[(pv.en==0)&(pv.bn>0)]
    print('BN zero lookups while EN did lookups:',len(skip),'; reverse:',len(skip2))
